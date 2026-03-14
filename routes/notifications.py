from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from database import db
from ai.auth import verify_token
from ai.location import calculate_distance

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/users/login")

@router.get("/nearby-cases")
def get_nearby_cases(token: str = Depends(oauth2_scheme)):
    # Verify token
    email = verify_token(token)
    if not email:
        raise HTTPException(status_code=401, detail="Invalid token!")

    # Get user location
    user = db.users.find_one({"email": email})
    if not user or "location" not in user:
        raise HTTPException(status_code=400, detail="User location not found!")

    user_lat = user["location"].get("lat", 0)
    user_lng = user["location"].get("lng", 0)

    # Get all active missing persons
    all_cases = list(db.missing_persons.find(
        {"status": "active"},
        {"_id": 0}
    ))

    # Filter nearby cases within 50km
    nearby_cases = []
    for case in all_cases:
        case_lat = case.get("last_seen_lat", 0)
        case_lng = case.get("last_seen_lng", 0)

        if case_lat and case_lng:
            distance = calculate_distance(user_lat, user_lng, case_lat, case_lng)
            if distance <= 50:
                case["distance_km"] = round(distance, 2)
                nearby_cases.append(case)
        else:
            # If no location, show all cases
            nearby_cases.append(case)

    return {
        "nearby_cases": nearby_cases,
        "total": len(nearby_cases)
    }

@router.get("/warnings")
def get_warnings(token: str = Depends(oauth2_scheme)):
    # Verify token
    email = verify_token(token)
    if not email:
        raise HTTPException(status_code=401, detail="Invalid token!")

    # Get all warnings from database
    warnings = list(db.warnings.find(
        {"status": "active"},
        {"_id": 0}
    ))

    return {
        "warnings": warnings,
        "total": len(warnings)
    }

@router.post("/add-warning")
def add_warning(
    warning_type: str,
    description: str,
    location: str,
    lat: float = 0.0,
    lng: float = 0.0,
    token: str = Depends(oauth2_scheme)
):
    # Verify token
    email = verify_token(token)
    if not email:
        raise HTTPException(status_code=401, detail="Invalid token!")

    warning = {
        "warning_id": str(__import__('uuid').uuid4()),
        "warning_type": warning_type,
        "description": description,
        "location": location,
        "lat": lat,
        "lng": lng,
        "reported_by": email,
        "status": "active",
        "created_at": str(__import__('datetime').datetime.now())
    }

    db.warnings.insert_one(warning)
    return {"message": "Warning added successfully!", "warning_id": warning["warning_id"]}

@router.get("/sighting-clusters")
def get_sighting_clusters():
    # Find locations where multiple people spotted same person
    pipeline = [
        {
            "$group": {
                "_id": {
                    "person_id": "$person_id",
                    "location": "$location"
                },
                "count": {"$sum": 1},
                "sightings": {"$push": "$$ROOT"},
                "avg_score": {"$avg": "$ai_match_score"}
            }
        },
        {
            "$match": {
                "count": {"$gte": 2}
            }
        },
        {
            "$sort": {"count": -1}
        }
    ]

    clusters = list(db.sightings.aggregate(pipeline))

    # Clean up for response
    result = []
    for cluster in clusters:
        person = db.missing_persons.find_one(
            {"person_id": cluster["_id"]["person_id"]},
            {"_id": 0, "name": 1, "age": 1, "photos": 1}
        )
        result.append({
            "person_id": cluster["_id"]["person_id"],
            "person_name": person["name"] if person else "Unknown",
            "location": cluster["_id"]["location"],
            "sighting_count": cluster["count"],
            "average_match_score": round(cluster["avg_score"] or 0, 2),
            "confidence": "VERY HIGH" if cluster["count"] >= 3 else "HIGH"
        })

    return {
        "clusters": result,
        "total": len(result)
    }