from pymongo import MongoClient
from dotenv import load_dotenv
import os

# Load the .env file
load_dotenv()

# Get the values from .env
MONGO_URL = os.getenv("MONGO_URL")
DATABASE_NAME = os.getenv("DATABASE_NAME")

# Connect to MongoDB
client = MongoClient(MONGO_URL)
db = client[DATABASE_NAME]

# Test connection
try:
    client.server_info()
    print("✅ Database connected successfully!")
except Exception as e:
    print("❌ Database connection failed:", e)
