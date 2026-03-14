from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from database import db
from ai.auth import verify_token
import os
import uuid

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/users/login")

@router.put("/update")
async def update_profile(
    phone: str = Form(""),
    date_of_birth: str = Form(""),
    address: str = Form(""),
    profile_pic: UploadFile = File(None),
    token: str = Depends(oauth2_scheme)
):
    # Verify token
    email = verify_token(token)
    if not email:
        raise HTTPException(status_code=401, detail="Invalid token!")

    # Save profile pic if uploaded
    profile_pic_path = None
    if profile_pic and profile_pic.filename:
        os.makedirs("profile_pics", exist_ok=True)
        pic_filename = f"{uuid.uuid4()}_{profile_pic.filename}"
        profile_pic_path = f"profile_pics/{pic_filename}"
        with open(profile_pic_path, "wb") as f:
            content = await profile_pic.read()
            f.write(content)

    # Build update data
    update_data = {}
    if phone:
        update_data["phone"] = phone
    if date_of_birth:
        update_data["date_of_birth"] = date_of_birth
    if address:
        update_data["address"] = address
    if profile_pic_path:
        update_data["profile_pic"] = profile_pic_path

    # Update user in database
    db.users.update_one(
        {"email": email},
        {"$set": update_data}
    )

    return {"message": "Profile updated successfully!"}

@router.get("/me")
def get_profile(token: str = Depends(oauth2_scheme)):
    # Verify token and get email
    email = verify_token(token)
    if not email:
        raise HTTPException(status_code=401, detail="Invalid token!")

    # Get user from database
    user = db.users.find_one({"email": email}, {"_id": 0, "password": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found!")

    # Add karma score if not present
    if "karma_score" not in user:
        user["karma_score"] = 0

    return user