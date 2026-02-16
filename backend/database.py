# backend/database.py
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv("backend/.env")

# Get connection details
MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DB = os.getenv("MONGODB_DB")

# print(f"[DEBUG] MONGODB_DB: {MONGODB_DB}")  #  temporary line

# Create connection
client = AsyncIOMotorClient(MONGODB_URI)
db = client[MONGODB_DB]
