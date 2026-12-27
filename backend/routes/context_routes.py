from datetime import datetime,timezone,timedelta
import httpx
from fastapi import APIRouter,Depends
from backend.auth import get_current_user
from backend.database import get_db
from backend.routes.restaurant_routes import require_profile
from backend.services.restaurant_service import CITY_COORDINATES
router=APIRouter(prefix="/api/context",tags=["Context"])
@router.get("")
def context(uid=Depends(get_current_user),db=Depends(get_db)):
    profile=require_profile(db,uid)
    hour=datetime.now(timezone(timedelta(hours=5,minutes=30))).hour
    meal="breakfast" if 5<=hour<11 else "lunch" if 11<=hour<15 else "snacks" if 15<=hour<18 else "dinner"
    weather=None
    try:
        lat,lng=CITY_COORDINATES[profile.city]
        r=httpx.get("https://api.open-meteo.com/v1/forecast",params={"latitude":lat,"longitude":lng,"current":"temperature_2m,weather_code"},timeout=3)
        r.raise_for_status()
        w=r.json()["current"]
        weather={"temperature":w["temperature_2m"],"code":w["weather_code"]}
    except Exception: pass
    suggestion=f"Suggest something good for {meal} based on my preferences."
    if weather and weather["code"]>=51: suggestion="It's rainy today. Suggest a warm snack that fits my preferences."
    elif weather and weather["temperature"]>=30: suggestion="Suggest a refreshing meal for today's heat, within my preferences."
    return {"meal":meal,"city":profile.city,"weather":weather,"suggestion":suggestion}

import asyncio,json
from uuid import UUID
from fastapi import HTTPException
from starlette.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool
from backend.database import SessionLocal
from backend.services.order_service import track_order

@router.get("/orders/{order_id}/stream")
async def order_stream(order_id:UUID,uid=Depends(get_current_user)):
    def snapshot():
        with SessionLocal() as db:
            return track_order(db,require_profile(db,uid),order_id)
    try: initial=await run_in_threadpool(snapshot)
    except ValueError: raise HTTPException(404,"Order not found")
    async def events():
        result=initial; last=None
        while True:
            if result["status"]!=last:
                yield "data: "+json.dumps(result)+"\n\n"
                last=result["status"]
            if last in {"DELIVERED","CANCELLED"}: break
            await asyncio.sleep(3)
            result=await run_in_threadpool(snapshot)
    return StreamingResponse(events(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})
