# Users Schema Folder (`backend/app/database/schemas/users`)

This folder contains everything needed to define, validate, and interact with the **`users`** collection in MongoDB.

It includes:
- Pydantic models that define the shape of a user
- Database (repository) functions that read/write user documents
- A MongoDB JSON Schema validator to enforce structure at the database level
- A seed script to create/update a few test users for development
- A package `__init__.py` to make imports cleaner across the codebase

It does **not** include:
- API routes/endpoints (FastAPI routers)
- Authentication flows (login, OAuth, password management)
- Survey logic and survey storage (belongs in `user_surveys`)
- Plan generation or plan storage (belongs in `user_plans`)
- Workout session tracking (belongs in `workout_sessions`)
- Any UI logic

---

## Files Overview

### `user_model.py`
Defines all **Pydantic models** and enums for the `users` collection.

**What it does**
- Defines the user document structure (`UserBase`, `UserInDB`)
- Defines request payload models (`UserCreate`, `UserUpdate`)
- Defines a safe response model (`UserPublic`)
- Defines enums for controlled fields:
  - `AuthProvider` (email/google/apple)
  - `UserStatus` (active/disabled/deleted)
  - `UnitSystem` (imperial/metric)
  - `ExperienceLevel` (Beginner/Intermediate/Advanced)
- Provides helper utilities:
  - `now_utc()` for consistent UTC timestamps
  - `PyObjectId` for validating/converting Mongo `_id` values to JSON-safe strings
- Normalizes emails to lowercase with a `field_validator`

**What it does NOT do**
- Does not connect to MongoDB
- Does not create indexes
- Does not create collections or apply schema validation
- Does not implement login/authentication logic
- Does not store survey answers or plan history

---

### `users_collection.py`
Provides the **database access layer** (repository functions) for the `users` collection using your shared Mongo client (`get_db()`).

**What it does**
- Loads the users collection name from environment variables (`MONGODB_USERS_COLLECTION`)
- Exposes functions to interact with MongoDB:
  - `ensure_user_indexes()` (create indexes like unique email)
  - `create_user()` (insert a new user)
  - `get_user_by_id()` / `get_user_by_email()` (read users)
  - `update_user()` (PATCH updates using dot-notation for nested fields)
  - `set_last_login()` (updates last login timestamp)
  - `soft_delete_user()` (marks status as deleted)
  - `hard_delete_user()` (removes document from DB)
- Converts string IDs into MongoDB `ObjectId` safely (`convert_to_object_id`)
- Supports true partial updates without overwriting nested objects

**What it does NOT do**
- Does not define the Pydantic model structure (that is `user_model.py`)
- Does not implement API endpoints or request/response handling
- Does not implement authorization checks (e.g., “only admins can delete”)
- Does not implement password hashing, OAuth token verification, or sessions
- Does not generate workout plans or run survey logic

---

### `user_schema.py`
Defines a **MongoDB JSON Schema validator** for the users collection and provides a function to apply it.

**What it does**
- Defines `USER_VALIDATOR` using Mongo’s `$jsonSchema`
- Enforces required fields, types, and allowed enum values at the database level
- Provides `apply_user_schema_validation()` to:
  - modify an existing collection (`collMod`) or
  - create the collection with a validator if it doesn't exist

**What it does NOT do**
- Does not insert, update, or query user documents (that is `users_collection.py`)
- Does not create indexes (that is `ensure_user_indexes()` in `users_collection.py`)
- Does not replace application validation — it only adds a database safety net
- Does not store survey data or plan history

---

### `seed_users.py`
A development helper script to **seed** the `users` collection with a few test users.

**What it does**
- Connects to MongoDB and inserts sample users
- Uses **upsert** so it can be run repeatedly without duplicating users
- Creates the important indexes (typically unique email)
- Prints counts for inserted/updated/matched documents

**What it does NOT do**
- Does not run inside the FastAPI server automatically
- Does not create surveys, plans, or workout sessions
- Does not implement signup/login flows
- Does not generate realistic user activity; it only seeds static test users

**How to run**
```bash
python -m backend.app.database.schemas.users.seed_users