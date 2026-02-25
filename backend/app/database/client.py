# backend/app/database/client.py
"""
module for database connection.
"""
from motor.motor_asyncio import AsyncIOMotorClient
from backend.app.core.config import settings

_CLIENT = None

def get_client() -> AsyncIOMotorClient:
    """
    Get MongoDB instance.
    """
    global _CLIENT
    if _CLIENT is None:
        _CLIENT = AsyncIOMotorClient(settings.MONGODB_URI)
    return _CLIENT

def get_db():
    """
    Get a reference to the database.
    """
    return get_client()[settings.MONGODB_DB]
