# user_surveys

This folder contains the **database-layer schema + models + helpers** for the `user_surveys` MongoDB collection.

A **user survey** is an immutable-ish snapshot of onboarding answers (or a later re-take) that the backend can use to generate a workout plan. Surveys are stored as **history** (multiple per user over time).

**Collection name (from `.env`):**
- `MONGODB_USERS_SURVEY_COLLECTION=user_surveys`

**Key relationship:**
- Each survey document belongs to a user via `user_id` → `users._id`.
- When a new survey is created, the owning user is updated so `users.latest_survey_id` points to the new survey.

---

## What this folder DOES

- Defines **Pydantic models** for survey payloads and stored documents.
- Provides **async Motor helpers** to create/query/update/delete survey documents.
- Applies a **MongoDB JSON schema validator** to enforce document shape at the database level.
- Provides an optional **seed script** to insert sample survey documents for development/testing.
- Updates the `users` collection’s `latest_survey_id` pointer when inserting surveys.

---

## What this folder DOES NOT do

- Does **not** define API routes/endpoints (FastAPI routers/controllers).
- Does **not** handle authentication/authorization or user identity resolution.
- Does **not** generate workout plans (that belongs in your `user_plans` logic).
- Does **not** store “app defaults” (those belong in `users.preferences`).
- Does **not** schedule workouts on a calendar or generate dated workout schedules.
- Does **not** enforce cross-collection referential integrity beyond the pointer update (MongoDB doesn’t do FK constraints).

---

## Files

### `user_survey_model.py`
**Purpose**
- Defines the Pydantic models and enums representing a survey submission:
  - `FitnessGoal`, `WorkoutDurationMinutes`
  - `UserSurveyCreate` (create payload)
  - `UserSurveyUpdate` (PATCH payload)
  - `UserSurveyInDB` (Mongo document representation, `_id` aliased)
  - `UserSurveyPublic` (shape returned to the client, IDs as strings)
- Reuses shared user helpers/types (like `PyObjectId`, `now_utc`, `ExperienceLevel`) to stay consistent with your `users` schema.

**What it does NOT do**
- Does not talk to MongoDB directly.
- Does not create indexes.
- Does not update `users.latest_survey_id`.
- Does not generate plans or templates.

---

### `user_surveys_collection.py`
**Purpose**
- Implements the database access layer for `user_surveys` using **Motor**:
  - `ensure_user_survey_indexes()`  
    Creates performance indexes on `user_id` and `(user_id, created_at desc)`.
  - `create_user_survey()`  
    Inserts a survey doc and **updates `users.latest_survey_id`** to point to it.
  - `get_user_survey_by_id()`, `list_user_surveys_for_user()`, `get_latest_user_survey_for_user()`  
    Fetch survey documents efficiently.
  - `update_user_survey()`  
    Patches a survey (useful for admin/debug; most apps treat surveys as historical).
  - `delete_user_survey()`  
    Hard deletes a survey document.

**Important behavior**
- Stores `user_id` as a real **ObjectId** in Mongo (not a string), so queries/indexes stay efficient.
- If the owning user cannot be updated (user missing), it performs **best-effort cleanup** to avoid leaving an orphan survey document.

**What it does NOT do**
- Does not define HTTP endpoints or request handlers.
- Does not validate data beyond what the Pydantic models already enforce.
- Does not calculate or derive a workout plan.
- Does not update `users.preferences` unless you explicitly add that logic later.

---

### `user_survey_schema.py`
**Purpose**
- Defines a MongoDB `$jsonSchema` validator (`USER_SURVEY_VALIDATOR`) enforcing:
  - required fields exist
  - correct BSON types are stored (e.g., `user_id` is `objectId`)
  - enums are enforced (`experience_level`, `goal`, duration values)
  - timestamps are BSON dates
- Provides `apply_user_survey_schema_validation()` which:
  - applies `collMod` to update an existing collection validator
  - creates the collection with validation if it doesn’t exist

**What it does NOT do**
- Does not create indexes (that’s in `user_surveys_collection.py`).
- Does not seed data.
- Does not enforce “foreign keys” beyond requiring types (MongoDB can’t ensure `user_id` exists in `users`).

---

### `seed_user_surveys.py`
**Purpose**
- Development-only seed script (uses **PyMongo**, not Motor):
  1. Looks up users by email from the `users` collection.
  2. Upserts matching survey documents into `user_surveys`.
  3. Updates `users.latest_survey_id` to point to the seeded survey.
- Designed to be **idempotent**: re-running the script won’t create duplicate seed surveys for the same `(user_id, version, source)`.

**What it does NOT do**
- Not used by the running app (you run it manually).
- Does not apply DB schema validation rules (that’s `user_survey_schema.py`).
- Does not attempt to generate plans.

**How to run**
```bash
python -m backend.app.database.schemas.user_surveys.seed_user_surveys