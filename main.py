from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import db
from routes.users import router as user_router
from routes.missing import router as missing_router
from routes.sightings import router as sighting_router
from routes.profile import router as profile_router
from routes.notifications import router as notification_router
from routes.admin import router as admin_router

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(user_router, prefix="/users")
app.include_router(missing_router, prefix="/missing")
app.include_router(sighting_router, prefix="/sightings")
app.include_router(profile_router, prefix="/profile")
app.include_router(notification_router, prefix="/notifications")
app.include_router(admin_router, prefix="/admin")

@app.get("/")
def home():
    return {"message": "SafeFind API is running!"}