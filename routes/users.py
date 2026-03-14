from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from database import db
from ai.auth import hash_password, verify_password, create_access_token, verify_token

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/users/login")

# Registration model
class User(BaseModel):
    name: str
    email: str
    phone: str
    password: str
    lat: float = 0.0
    lng: float = 0.0

@router.post("/register")
def register_user(user: User):
    # Check if email already exists
    existing = db.users.find_one({"email": user.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered!")

    # Hash the password before saving
    hashed = hash_password(user.password)

    # Save user to database with location
    new_user = {
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "password": hashed,
        "location": {
            "lat": user.lat,
            "lng": user.lng
        },
        "karma_score": 0
    }
    db.users.insert_one(new_user)
    return {"message": "User registered successfully!"}

@router.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    # Find user by email
    user = db.users.find_one({"email": form_data.username})
    if not user:
        raise HTTPException(status_code=400, detail="Email not found!")

    # Check password
    if not verify_password(form_data.password, user["password"]):
        raise HTTPException(status_code=400, detail="Wrong password!")

    # Create JWT token
    token = create_access_token({"sub": user["email"]})
    return {
        "access_token": token,
        "token_type": "bearer",
        "name": user["name"],
        "email": user["email"]
    }

@router.get("/me")
def get_current_user(token: str = Depends(oauth2_scheme)):
    # Get current logged in user using token
    email = verify_token(token)
    if not email:
        raise HTTPException(status_code=401, detail="Invalid or expired token!")

    user = db.users.find_one({"email": email}, {"_id": 0, "password": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found!")

    return user
@router.get("/leaderboard")
def get_leaderboard():
    users = list(db.users.find(
        {},
        {"_id": 0, "password": 0, "email": 0}
    ).sort("karma_score", -1).limit(20))
    return {"users": users}