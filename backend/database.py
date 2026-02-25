# backend/database.py
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from pathlib import Path
import os


# Load environment variables from backend/.env reliably
load_dotenv(Path(__file__).resolve().parent / ".env")

# Get connection details
MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DB = os.getenv("MONGODB_DB")

# print(f"[DEBUG] MONGODB_DB: {MONGODB_DB}")  #  temporary line

# Create connection
client = AsyncIOMotorClient(MONGODB_URI)
db = client[MONGODB_DB]
