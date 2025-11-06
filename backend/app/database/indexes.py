"""
Module for atabase index management.
Verifies that the right indexes exist in the database.
"""
from app.database.client import get_db

async def verify_indexes():
    """
    Verify and create MongoDB indexes for the 'workouts' collection.
    """
    db = get_db()
    await db["workouts"].create_index("days_per_week")
    await db["workouts"].create_index([("days_per_week", 1), ("version", 1)])
