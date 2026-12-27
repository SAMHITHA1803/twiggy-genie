import math
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from backend.models import Restaurant,Dish,Profile
from backend.services.guardrails import check_dish_safety,normalize_allergens
CITY_COORDINATES={"Bengaluru":(12.9716,77.5946),"Mumbai":(19.076,72.8777),"Delhi":(28.6139,77.2090),"Hyderabad":(17.385,78.4867),"Chennai":(13.0827,80.2707),"Pune":(18.5204,73.8567)}

def calculate_distance(lat1,lng1,lat2,lng2):
    lat1,lng1,lat2,lng2=map(math.radians,[lat1,lng1,lat2,lng2])
    a=math.sin((lat2-lat1)/2)**2+math.cos(lat1)*math.cos(lat2)*math.sin((lng2-lng1)/2)**2
    return 6371*2*math.asin(math.sqrt(min(1,max(0,a))))

def get_user_coordinates(profile):
    if profile.latitude is not None and profile.longitude is not None: return profile.latitude,profile.longitude
    return CITY_COORDINATES[profile.city]

def get_distance(profile,restaurant):
    lat,lng=get_user_coordinates(profile)
    return calculate_distance(lat,lng,restaurant.lat,restaurant.lng)

def calculate_eta(distance,prep_minutes):
    return prep_minutes+math.ceil(distance*3)

def serialize_dish(dish,distance):
    return {"id":dish.id,"restaurant_id":dish.restaurant_id,"name":dish.name,"veg_type":dish.veg_type,"jain_friendly":dish.jain_friendly,"spice_level":dish.spice_level,"allergens":dish.allergens,"price":float(dish.price),"rating":float(dish.rating or 0),"prep_minutes":dish.prep_minutes,"eta_minutes":calculate_eta(distance,dish.prep_minutes)}

def search_restaurants(db,profile,query=None,cuisine=None,max_price=None,min_rating=None,max_eta=None,veg_only=False,limit=10,min_spice=None,max_spice=None,exclude_allergens=None):
    stmt=select(Restaurant).options(selectinload(Restaurant.dishes)).where(Restaurant.city==profile.city,Restaurant.is_open.is_(True))
    if min_rating is not None: stmt=stmt.where(Restaurant.rating>=min_rating)
    cap=min(float(profile.budget),float(max_price)) if max_price is not None else float(profile.budget)
    excluded=normalize_allergens(exclude_allergens or [])
    results=[]
    for r in db.scalars(stmt).all():
        if cuisine and cuisine.lower() not in str(r.cuisine).lower(): continue
        distance=get_distance(profile,r)
        dishes=[]
        for d in r.dishes:
            if not check_dish_safety(d,profile)[0] or (veg_only and d.veg_type!="veg"): continue
            if excluded & normalize_allergens(d.allergens): continue
            if float(d.price)>cap: continue
            if min_spice is not None and d.spice_level<min_spice: continue
            if max_spice is not None and d.spice_level>max_spice: continue
            if max_eta is not None and calculate_eta(distance,d.prep_minutes)>max_eta: continue
            if query and query.lower() not in f"{r.name} {r.cuisine} {d.name}".lower(): continue
            dishes.append(serialize_dish(d,distance))
        if dishes:
            dishes.sort(key=lambda d:(d["price"],-d["rating"],d["eta_minutes"]))
            results.append({"id":r.id,"name":r.name,"city":r.city,"cuisine":r.cuisine,"rating":float(r.rating or 0),"price_band":r.price_band,"is_open":True,"distance_km":round(distance,2),"min_price":min(d["price"] for d in dishes),"eta_minutes":min(d["eta_minutes"] for d in dishes),"matching_dish_count":len(dishes),"matching_dishes":dishes[:5]})
    return sorted(results,key=lambda r:(-r["rating"],r["eta_minutes"],r["min_price"]))[:limit]

def get_menu(db,profile,restaurant_id,max_price=None,veg_only=False):
    r=db.get(Restaurant,restaurant_id)
    if not r: raise ValueError("Restaurant not found")
    if r.city!=profile.city: raise ValueError("Restaurant is outside your city")
    if not r.is_open: raise ValueError("Restaurant is closed")
    distance=get_distance(profile,r)
    dishes=[serialize_dish(d,distance) for d in db.scalars(select(Dish).where(Dish.restaurant_id==restaurant_id)).all() if check_dish_safety(d,profile)[0] and (not veg_only or d.veg_type=="veg") and (max_price is None or float(d.price)<=max_price)]
    return {"restaurant_id":r.id,"restaurant_name":r.name,"distance_km":round(distance,2),"dish_count":len(dishes),"dishes":sorted(dishes,key=lambda d:d["price"])}
