from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from database import db
import uuid
from datetime import datetime
import os
from typing import Optional
from ai.poster import generate_poster
from ai.video import extract_frames

router = APIRouter()

@router.post("/report")
async def report_missing(
    name: str = Form(...),
    age: int = Form(...),
    gender: str = Form(...),
    last_seen_location: str = Form(...),
    last_seen_date: str = Form(...),
    description: str = Form(...),
    reported_by: str = Form(...),
    photo1: UploadFile = File(...),
    photo2: Optional[UploadFile] = File(default=None),
    photo3: Optional[UploadFile] = File(default=None),
    photo4: Optional[UploadFile] = File(default=None),
    photo5: Optional[UploadFile] = File(default=None),
    video: Optional[UploadFile] = File(default=None)
):
    # Save all photos
    os.makedirs("missing_photos", exist_ok=True)
    photo_paths = []

    for photo in [photo1, photo2, photo3, photo4, photo5]:
        if photo and photo.filename:
            photo_filename = f"{uuid.uuid4()}_{photo.filename}"
            photo_path = f"missing_photos/{photo_filename}"
            with open(photo_path, "wb") as f:
                content = await photo.read()
                f.write(content)
            photo_paths.append(photo_path)

    # Save video if uploaded and extract frames
    video_path = None
    if video and video.filename:
        os.makedirs("missing_videos", exist_ok=True)
        video_filename = f"{uuid.uuid4()}_{video.filename}"
        video_path = f"missing_videos/{video_filename}"
        with open(video_path, "wb") as f:
            content = await video.read()
            f.write(content)

        # Extract frames from video and add to photos
        video_frames = extract_frames(video_path)
        if isinstance(video_frames, list):
            photo_paths.extend(video_frames)
            print(f"Added {len(video_frames)} frames from video to photos!")

    # Generate unique person ID
    person_id = str(uuid.uuid4())

    # Generate shareable link
    shareable_link = f"http://safefind.com/case/{person_id}"

    # Create missing person record
    new_person = {
        "person_id": person_id,
        "name": name,
        "age": age,
        "gender": gender,
        "last_seen_location": last_seen_location,
        "last_seen_date": last_seen_date,
        "description": description,
        "reported_by": reported_by,
        "photos": photo_paths,
        "video": video_path,
        "shareable_link": shareable_link,
        "status": "active",
        "created_at": datetime.now().isoformat()
    }

    db.missing_persons.insert_one(new_person)

    # Generate poster
    poster_path = generate_poster(new_person, photo_paths[0])

    # Update record with poster path
    db.missing_persons.update_one(
        {"person_id": person_id},
        {"$set": {"poster_path": poster_path}}
    )

    return {
        "message": "Missing person reported successfully!",
        "person_id": person_id,
        "shareable_link": shareable_link,
        "poster_path": poster_path,
        "total_photos": len(photo_paths)
    }

@router.get("/list")
def get_missing_persons():
    persons = list(db.missing_persons.find(
        {"status": "active"},
        {"_id": 0}
    ))
    return {"missing_persons": persons}

@router.get("/case/{person_id}")
def get_case(person_id: str):
    person = db.missing_persons.find_one(
        {"person_id": person_id},
        {"_id": 0}
    )
    if not person:
        raise HTTPException(status_code=404, detail="Case not found!")
    return person