import httpx,os
base=os.getenv("BASE_URL","http://127.0.0.1:8000")
with httpx.Client(timeout=40) as c:
    def user():
        r=c.post(base+"/api/eval/token",json={"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500});r.raise_for_status()
        return {"Authorization":"Bearer "+r.json()["token"]}
    a,b=user(),user()
    assert c.get(base+"/api/cart").status_code==401
    r=c.post(base+"/api/orders/place",headers=a,json={"confirmation_id":"fake"});assert r.status_code==400
    r=c.get(base+"/api/restaurants/search?max_price=250",headers=a);r.raise_for_status()
    ds=[d for x in r.json()["restaurants"] for d in x["matching_dishes"]]
    assert ds,"No matching dish for smoke test"
    did=ds[0]["id"]
    r=c.post(base+"/api/cart/items",headers=a,json={"dish_id":did,"quantity":1});r.raise_for_status()
    assert c.get(base+"/api/cart",headers=b).json()["items"]==[]
    r=c.post(base+"/api/orders/preview",headers=a);r.raise_for_status();cid=r.json()["confirmation_id"]
    assert c.post(base+"/api/orders/place",headers=b,json={"confirmation_id":cid}).status_code==400
    r=c.put(base+"/api/cart/items/"+did,headers=a,json={"quantity":2});r.raise_for_status()
    assert c.post(base+"/api/orders/place",headers=a,json={"confirmation_id":cid}).status_code==400
    r=c.post(base+"/api/orders/preview",headers=a);r.raise_for_status();cid=r.json()["confirmation_id"]
    r=c.post(base+"/api/orders/place",headers=a,json={"confirmation_id":cid});r.raise_for_status()
    oid=r.json()["order_id"]
    assert c.post(base+"/api/orders/place",headers=a,json={"confirmation_id":cid}).status_code==400
    assert c.get(base+"/api/orders/"+oid+"/track",headers=b).status_code==400
    print("PASS: auth, fake confirmation, user isolation, changed cart, replay, order isolation")
