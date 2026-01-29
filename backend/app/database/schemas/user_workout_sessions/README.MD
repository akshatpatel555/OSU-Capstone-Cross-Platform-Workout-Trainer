# user_workout_sessions (Workout History)

This folder contains the **database-layer schema, models, and helpers** for storing **completed workout sessions** in MongoDB.

A “workout session” here means: **what the user actually did** (history), stored as **one document per completed workout**.

---

## What this package is responsible for

- Defining the **shape** of a workout session document (Pydantic models)
- Enforcing that shape at the **database level** (MongoDB JSON Schema validator)
- Providing **async (Motor) CRUD helpers** for reading/writing workout sessions
- Creating the **indexes** that support common queries (timeline/history, plan-scoped queries)
- (Optional) providing a **seed script** for local development/testing

---

## What this package is NOT responsible for

- **Generating workout plans**
  - Plans and templates live in `workout_templates` and `user_plans`.
- **Deciding what workout a user should do next**
  - That logic belongs in your plan/orchestration logic (likely `user_plans` + services layer).
- **Validating business rules beyond basic structure**
  - Example: “the user must follow the plan exactly” or “workout must match template exercises” is not enforced here.
- **Calculating personalized metrics or analytics**
  - Example: progressive overload suggestions, PR detection, fatigue scoring, etc.
- **Handling authentication/authorization**
  - These helpers assume you already know the correct `user_id`.
- **Serving API routes**
  - This package is purely DB-layer. Routes/controllers should live elsewhere.

---

## How sessions reference exercises

Workout sessions store exercises as:

- `exercises[].exercise_id` (a **string**)

This is intentional and matches your existing exercises data model:

- `exercises` collection has a unique index on `exercise_id`
- That gives you a stable ID that doesn’t change across environments like Mongo `_id` might

---

## Files in this folder

### 1) `user_workout_session_model.py`

**What it does**
- Defines Pydantic models for workout sessions:
  - `PerformedSet` (reps/weight + optional rpe/rir + completed)
  - `PerformedExercise` (exercise_id + sets)
  - `SessionTotals` (optional precomputed totals)
  - `UserWorkoutSessionCreate`, `UserWorkoutSessionInDB`, `UserWorkoutSessionPublic`, etc.
- Ensures IDs are JSON-friendly via `PyObjectId`
- Enforces a basic identity rule:
  - requires at least one of `workout_key` or `workout_label`

**What it does NOT do**
- It does not check that `exercise_id` exists in the database
- It does not compute totals (volume/sets/reps) for you
- It does not enforce plan-template matching (that’s higher-level business logic)

---

### 2) `user_workout_session_schema.py`

**What it does**
- Defines a MongoDB `$jsonSchema` validator for the collection:
  - Enforces required fields like `user_id`, `date`, `exercises`, timestamps
  - Enforces nested structure of `exercises[]` and `sets[]`
  - Enforces value types and basic constraints (min/max, etc.)
- Provides:
  - `apply_user_workout_session_schema_validation()`
  - Uses `collMod` if collection exists, or creates it with validator if missing

**What it does NOT do**
- Does not create indexes
- Does not validate cross-collection references (Mongo schema validation can’t verify “exercise_id exists”)
- Does not enforce application-level rules like “must have at least 1 exercise” (unless you later add `minItems`)

---

### 3) `user_workout_session_collection.py`

**What it does**
- Provides async Motor helpers:
  - `ensure_user_workout_session_indexes()`
    - compound index: `(user_id, date desc)`
    - additional index: `plan_instance_id`
  - `create_user_workout_session()`
    - converts `user_id` / `plan_instance_id` to ObjectId
    - sets `created_at` / `updated_at`
    - validates referenced `exercise_id` values exist in the exercises collection
  - read helpers:
    - `get_user_workout_session_by_id()`
    - `list_user_workout_sessions_for_user()`
    - `list_user_workout_sessions_for_plan()`
  - optional mutation helpers:
    - `update_user_workout_session()` (treats exercises/totals as replacements if provided)
    - `delete_user_workout_session()`

**What it does NOT do**
- Does not compute `totals` automatically
- Does not enforce plan progression updates (like incrementing `user_plans.progress`)
- Does not update `users.active_plan_id` or any other user fields
- Does not provide API-level validation (it assumes upstream layers handle permissions)

---

### 4) `__init__.py`

**What it does**
- Makes this folder a Python package
- Re-exports models and helper functions so other modules can import cleanly:
  - `from ...user_workout_sessions import create_user_workout_session`

**What it does NOT do**
- No business logic
- No database operations

---

### 5) `seed_user_workout_sessions.py` (optional)

**What it does**
- Seeds example workout session documents for local development/testing
- Looks up users by email
- Uses `users.active_plan_id` as `plan_instance_id` (if present)
- Validates referenced `exercise_id` values exist before inserting

**What it does NOT do**
- It does not generate realistic sessions based on templates
- It does not infer `exercise_id` values for you
  - you must update the seed script to match exercise IDs you actually have

---

## Collection name

This package uses the collection defined by:

- `MONGODB_USER_WORKOUTS_COLLECTION`

Your `.env` sets:

- `MONGODB_USER_WORKOUTS_COLLECTION=user_workout_sessions`

So sessions will be stored in the collection:

- `user_workout_sessions`

---

## Next steps (after this folder)

Common next steps once this DB layer exists:

- Add API routes (FastAPI) to:
  - create a session
  - list sessions for a user
  - list sessions for a plan
- Decide whether sessions should be immutable (recommended) or editable
- Optionally update plan progress when a session is created:
  - increment `user_plans.progress.total_workouts_completed`
  - update `current_week/current_day/next_workout_key`
- Decide if you want to compute `totals`:
  - on write (server calculates before insert), or
  - on read (computed dynamically), or
  - background analytics later