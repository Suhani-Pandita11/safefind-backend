from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from database import db
from ai.auth import verify_token
from ai.fake_detection import detect_fake_image
from ai.location import find_nearby_users, find_nearest_police
from ai.sms import alert_family, alert_police
from ai.liveness import check_liveness
from ai.body_analysis import compare_body
from ai.trust_score import calculate_final_score
import uuid
from datetime import datetime
import os
from ai.face import compare_faces

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/users/login")

@router.post("/upload")
async def upload_sighting(
    person_id: str = Form(...),
    location: str = Form(...),
    sighting_lat: float = Form(0.0),
    sighting_lng: float = Form(0.0),
    note: str = Form(""),
    photo: UploadFile = File(...),
    token: str = Depends(oauth2_scheme)
):
    # Verify token
    email = verify_token(token)
    if not email:
        raise HTTPException(status_code=401, detail="Invalid token!")

    # Save the photo
    os.makedirs("sighting_photos", exist_ok=True)
    photo_filename = f"{uuid.uuid4()}_{photo.filename}"
    photo_path = f"sighting_photos/{photo_filename}"

    with open(photo_path, "wb") as f:
        content = await photo.read()
        f.write(content)

    # Check liveness
    liveness_result = check_liveness(photo_path)

    # Check if image is fake
    fake_result = detect_fake_image(photo_path)
    if fake_result["is_fake"] and fake_result["confidence"] == "HIGH":
        return {
            "message": "⚠️ Suspicious image detected! Upload rejected.",
            "fake_detection": fake_result
        }

    # Get missing person's photos from database
    person = db.missing_persons.find_one({"person_id": person_id})

    ai_result = None
    body_result = None
    final_score_result = None

    if person and "photos" in person:
        # Face comparison
        ai_result = compare_faces(person["photos"], photo_path)
        print("AI Result:", ai_result)

        face_score = ai_result.get("similarity_score", 0) if ai_result else 0

        # If face score is low try body analysis
        if face_score < 70:
            body_result = compare_body(person["photos"][0], photo_path)
            print("Body Result:", body_result)
            body_score = body_result.get("body_similarity_score", 0) if body_result else 0
            best_score = max(face_score, body_score)
        else:
            best_score = face_score

        # Calculate final score with trust and liveness
        final_score_result = calculate_final_score(
            best_score,
            email,
            liveness_result.get("liveness_score", 50)
        )
        print("Final Score:", final_score_result)

    # Save sighting info to database
    sighting = {
        "sighting_id": str(uuid.uuid4()),
        "person_id": person_id,
        "location": location,
        "sighting_lat": sighting_lat,
        "sighting_lng": sighting_lng,
        "note": note,
        "photo_path": photo_path,
        "reported_by": email,
        "reported_at": datetime.now().isoformat(),
        "ai_match_score": ai_result.get("similarity_score") if ai_result else None,
        "body_match_score": body_result.get("body_similarity_score") if body_result else None,
        "final_score": final_score_result.get("final_score") if final_score_result else None,
        "match_level": final_score_result.get("match_level") if final_score_result else None,
        "alert_type": final_score_result.get("alert_level") if final_score_result else None,
        "face_type": ai_result.get("face_type_detected") if ai_result else None,
        "liveness_score": liveness_result.get("liveness_score"),
        "is_live": liveness_result.get("is_live"),
        "is_fake": fake_result["is_fake"],
        "fake_flags": fake_result["suspicious_reasons"]
    }

    db.sightings.insert_one(sighting)

    # Update karma score
    if final_score_result:
        karma_points = 0
        if final_score_result.get("match_level") == "HIGH":
            karma_points = 10
        elif final_score_result.get("match_level") == "MEDIUM":
            karma_points = 5
        elif final_score_result.get("match_level") == "LOW":
            karma_points = 2

        if karma_points > 0:
            db.users.update_one(
                {"email": email},
                {"$inc": {"karma_score": karma_points}}
            )

    # Find nearby users and police if location provided
    nearby_users = []
    nearest_police = None
    if sighting_lat and sighting_lng:
        nearby_users = find_nearby_users(sighting_lat, sighting_lng)
        nearest_police = find_nearest_police(sighting_lat, sighting_lng)

    # Handle alerts based on final score
    if final_score_result:
        alert_level = final_score_result.get("alert_level")

        if alert_level == "ALERT_FAMILY_AND_POLICE":
            # Get family phone number
            reporter = db.users.find_one(
                {"email": person.get("reported_by", "")}
            )
            if reporter and reporter.get("phone"):
                alert_family(
                    reporter["phone"],
                    person.get("name", "Missing Person"),
                    location
                )

            # Alert nearest police
            if nearest_police and nearest_police.get("phone"):
                alert_police(
                    nearest_police["phone"],
                    person.get("name", "Missing Person"),
                    location
                )

            return {
                "message": "🚨 HIGH CONFIDENCE MATCH! Family and nearest police alerted!",
                "sighting_id": sighting["sighting_id"],
                "ai_result": ai_result,
                "body_result": body_result,
                "final_score": final_score_result,
                "liveness": liveness_result,
                "fake_detection": fake_result,
                "nearby_users_alerted": len(nearby_users),
                "nearest_police": nearest_police
            }

        elif alert_level == "ALERT_FAMILY_ONLY":
            # Get family phone number
            reporter = db.users.find_one(
                {"email": person.get("reported_by", "")}
            )
            if reporter and reporter.get("phone"):
                alert_family(
                    reporter["phone"],
                    person.get("name", "Missing Person"),
                    location
                )

            return {
                "message": "⚠️ POSSIBLE MATCH! Family alerted for verification!",
                "sighting_id": sighting["sighting_id"],
                "ai_result": ai_result,
                "body_result": body_result,
                "final_score": final_score_result,
                "liveness": liveness_result,
                "fake_detection": fake_result,
                "nearby_users_alerted": len(nearby_users)
            }

    return {
        "message": "Sighting uploaded successfully!",
        "sighting_id": sighting["sighting_id"],
        "ai_result": ai_result,
        "body_result": body_result,
        "final_score": final_score_result,
        "liveness": liveness_result,
        "fake_detection": fake_result
    }

@router.get("/list/{person_id}")
def get_sightings(person_id: str):
    sightings = list(db.sightings.find(
        {"person_id": person_id},
        {"_id": 0}
    ))
    return {"sightings": sightings}