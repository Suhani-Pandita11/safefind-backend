from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from database import db
from ai.auth import verify_token
import uuid

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/users/login")

# Simple admin check
def verify_admin(token: str):
    email = verify_token(token)
    if not email:
        raise HTTPException(status_code=401, detail="Invalid token!")
    user = db.users.find_one({"email": email})
    print("User found:", user)
    print("is_admin value:", user.get("is_admin"))
    print("is_admin type:", type(user.get("is_admin")))
    if not user:
        raise HTTPException(status_code=403, detail="Admin access required!")
    return email

# ─── Missing Persons ───────────────────────────────────────

@router.get("/missing/all")
def get_all_missing(token: str = Depends(oauth2_scheme)):
    verify_admin(token)
    persons = list(db.missing_persons.find({}, {"_id": 0}))
    return {"missing_persons": persons, "total": len(persons)}

@router.get("/missing/high-priority")
def get_high_priority(token: str = Depends(oauth2_scheme)):
    verify_admin(token)
    high_priority_ids = db.sightings.distinct(
        "person_id",
        {"match_level": "HIGH"}
    )
    persons = list(db.missing_persons.find(
        {"person_id": {"$in": high_priority_ids}, "status": "active"},
        {"_id": 0}
    ))
    return {"high_priority_cases": persons, "total": len(persons)}

@router.put("/missing/solve/{person_id}")
def mark_solved(person_id: str, token: str = Depends(oauth2_scheme)):
    verify_admin(token)
    db.missing_persons.update_one(
        {"person_id": person_id},
        {"$set": {"status": "solved"}}
    )
    return {"message": "Case marked as solved!"}

@router.put("/missing/unsolve/{person_id}")
def mark_unsolved(person_id: str, token: str = Depends(oauth2_scheme)):
    verify_admin(token)
    db.missing_persons.update_one(
        {"person_id": person_id},
        {"$set": {"status": "active"}}
    )
    return {"message": "Case marked as unsolved!"}

# ─── Sightings ─────────────────────────────────────────────

@router.get("/sightings/all")
def get_all_sightings(token: str = Depends(oauth2_scheme)):
    verify_admin(token)
    sightings = list(db.sightings.find({}, {"_id": 0}))
    return {"sightings": sightings, "total": len(sightings)}

@router.get("/sightings/verified")
def get_verified_sightings(token: str = Depends(oauth2_scheme)):
    verify_admin(token)
    sightings = list(db.sightings.find(
        {"verified": True},
        {"_id": 0}
    ))
    return {"verified_sightings": sightings, "total": len(sightings)}

@router.put("/sightings/verify/{sighting_id}")
def verify_sighting(sighting_id: str, token: str = Depends(oauth2_scheme)):
    verify_admin(token)
    db.sightings.update_one(
        {"sighting_id": sighting_id},
        {"$set": {"verified": True}}
    )
    # Give bonus karma to reporter
    sighting = db.sightings.find_one({"sighting_id": sighting_id})
    if sighting:
        db.users.update_one(
            {"email": sighting["reported_by"]},
            {"$inc": {"karma_score": 15}}
        )
    return {"message": "Sighting verified! Reporter got +15 karma!"}

# ─── Police Stations ───────────────────────────────────────

@router.post("/police/add")
def add_police_station(
    name: str,
    address: str,
    phone: str,
    lat: float,
    lng: float,
    token: str = Depends(oauth2_scheme)
):
    verify_admin(token)
    station = {
        "station_id": str(uuid.uuid4()),
        "name": name,
        "address": address,
        "phone": phone,
        "lat": lat,
        "lng": lng
    }
    db.police_stations.insert_one(station)
    return {"message": "Police station added!", "station_id": station["station_id"]}

@router.get("/police/all")
def get_police_stations(token: str = Depends(oauth2_scheme)):
    verify_admin(token)
    stations = list(db.police_stations.find({}, {"_id": 0}))
    return {"stations": stations, "total": len(stations)}

# ─── Dashboard Stats ───────────────────────────────────────

@router.get("/stats")
def get_stats(token: str = Depends(oauth2_scheme)):
    verify_admin(token)
    total_missing = db.missing_persons.count_documents({"status": "active"})
    total_solved = db.missing_persons.count_documents({"status": "solved"})
    total_sightings = db.sightings.count_documents({})
    verified_sightings = db.sightings.count_documents({"verified": True})
    high_match_sightings = db.sightings.count_documents({"match_level": "HIGH"})
    total_users = db.users.count_documents({})

    return {
        "total_active_cases": total_missing,
        "total_solved_cases": total_solved,
        "total_sightings": total_sightings,
        "verified_sightings": verified_sightings,
        "high_match_sightings": high_match_sightings,
        "total_users": total_users
    }
