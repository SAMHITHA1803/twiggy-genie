from uuid import UUID
from decimal import Decimal
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from backend.auth import get_current_user
from backend.database import get_db
from backend.group_models import GroupSession,GroupMember,GroupItem
from backend.models import Profile,Dish,CartItem
from backend.routes.restaurant_routes import require_profile
from backend.services.cart_service import validate_dish,get_or_create_cart,get_cart_items

router=APIRouter(prefix="/api/groups",tags=["Group Orders"])
class GroupAdd(BaseModel):
    dish_id:str
    quantity:int=Field(ge=0,le=99,default=1)

def group(db,gid,uid,open_only=False):
    g=db.scalar(select(GroupSession).where(GroupSession.id==gid).with_for_update())
    if not g or not db.get(GroupMember,(gid,uid)): raise HTTPException(404,"Group not found; join using invite link")
    if open_only and g.status!="OPEN": raise HTTPException(409,"Group is closed")
    return g

def group_data(db,g,uid):
    rows=db.scalars(select(GroupItem).where(GroupItem.group_id==g.id)).all()
    items=[]
    for row in rows:
        dish=db.get(Dish,row.dish_id)
        items.append({"dish_id":row.dish_id,"name":dish.name,"quantity":row.quantity,"subtotal":float(dish.price*row.quantity),"mine":row.user_id==uid})
    return {"group_id":str(g.id),"host":g.host_id==uid,"status":g.status,"items":items,"total":round(sum(i["subtotal"] for i in items),2)}

@router.post("")
def create(uid=Depends(get_current_user),db=Depends(get_db)):
    require_profile(db,uid)
    g=GroupSession(host_id=uid)
    db.add(g); db.flush(); db.add(GroupMember(group_id=g.id,user_id=uid)); db.commit()
    return group_data(db,g,uid)

@router.post("/{gid}/join")
def join(gid:UUID,uid=Depends(get_current_user),db=Depends(get_db)):
    p=require_profile(db,uid)
    g=db.scalar(select(GroupSession).where(GroupSession.id==gid).with_for_update())
    if not g or g.status!="OPEN": raise HTTPException(404,"Invite not available")
    if db.get(Profile,g.host_id).city!=p.city: raise HTTPException(400,"Group members must be in the same city")
    db.execute(insert(GroupMember).values(group_id=gid,user_id=uid).on_conflict_do_nothing())
    db.commit()
    return group_data(db,g,uid)

@router.get("/{gid}")
def view(gid:UUID,uid=Depends(get_current_user),db=Depends(get_db)):
    return group_data(db,group(db,gid,uid),uid)

@router.put("/{gid}/items")
def add(gid:UUID,data:GroupAdd,uid=Depends(get_current_user),db=Depends(get_db)):
    g=group(db,gid,uid,True)
    old=db.get(GroupItem,(gid,uid,data.dish_id))
    if not data.quantity:
        if old: db.delete(old)
    else:
        dish=db.get(Dish,data.dish_id)
        try:
            validate_dish(dish,require_profile(db,uid))
            validate_dish(dish,db.get(Profile,g.host_id))
        except ValueError as exc: raise HTTPException(400,str(exc))
        if old: old.quantity=data.quantity
        else: db.add(GroupItem(group_id=gid,user_id=uid,dish_id=data.dish_id,quantity=data.quantity))
    db.flush()
    value=group_data(db,g,uid)
    if Decimal(str(value["total"]))>db.get(Profile,g.host_id).budget:
        raise HTTPException(400,"Shared cart exceeds host budget")
    db.commit()
    return value

@router.post("/{gid}/checkout")
def transfer(gid:UUID,uid=Depends(get_current_user),db=Depends(get_db)):
    g=group(db,gid,uid,True)
    if g.host_id!=uid: raise HTTPException(403,"Only the host can check out")
    p=db.scalar(select(Profile).where(Profile.id==uid).with_for_update())
    cart=get_or_create_cart(db,uid)
    if get_cart_items(db,cart.id): raise HTTPException(409,"Empty your personal cart before transferring the group cart")
    rows=db.scalars(select(GroupItem).where(GroupItem.group_id==gid)).all()
    if not rows: raise HTTPException(400,"Group cart is empty")
    total=Decimal(0); quantities={}
    try:
        for row in rows:
            dish=db.get(Dish,row.dish_id)
            validate_dish(dish,p)
            validate_dish(dish,db.get(Profile,row.user_id))
            total+=dish.price*row.quantity
            quantities[row.dish_id]=quantities.get(row.dish_id,0)+row.quantity
    except ValueError as exc: raise HTTPException(400,str(exc))
    if total>p.budget or any(q>99 for q in quantities.values()): raise HTTPException(400,"Group budget or quantity exceeded")
    for did,q in quantities.items(): db.add(CartItem(cart_id=cart.id,dish_id=did,quantity=q))
    cart.version+=1
    g.status="TRANSFERRED"
    db.commit()
    return {"message":"Shared cart transferred. Ask Genie to checkout, review the preview, and confirm."}
