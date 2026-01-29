# `user_plans` Schema Package

Path: `backend/app/database/schemas/user_plans/`

This folder contains the **database-layer** code for the `user_plans` collection. A `user_plans` document represents **a user’s plan instance** (the plan they are actively following), typically derived from:
- a **workout template** (by `template_plan_id`, e.g. `"4day_upper_lower_split"`)
- optionally a **survey submission** (by `survey_id`)

The code in this folder focuses on:
- defining the document shape (Pydantic models)
- enforcing schema rules at the MongoDB level (JSON Schema validator)
- creating indexes
- CRUD operations
- optionally seeding test data

---

## What this folder DOES do

Stores and retrieves a user’s plan instance in MongoDB  
References:
- `user_id` → `users._id` (Mongo ObjectId)
- `survey_id` → `user_surveys._id` (Mongo ObjectId, optional)
- `template_plan_id` → workout template key (`workout_plan_id`, string)

Tracks plan state like:
- `status` (active/paused/completed/abandoned)
- `current_week` + `current_day` OR `next_workout_key`
- progress counters (`progress`)
- user customizations (`overrides`, `swaps`)

Provides helper queries like “get active plan for a user”

---

## What this folder DOES NOT do

It does **not** generate the actual workout days/exercises for the user  
- It only stores a reference to the template and user-specific adjustments.

It does **not** decide which plan template a user should receive based on survey answers  
- That logic belongs in a service layer (e.g., `backend/app/services/plan_assignment_service.py`).

It does **not** validate that `template_plan_id` exists in `workout_templates`  
- That is a business/service responsibility (or can be enforced later with checks).

It does **not** create workout sessions or mark individual workouts complete  
- That belongs in a `workout_sessions` collection and related service logic.

It does **not** enforce “only one active plan per user” by default  
- You *can* enforce this later via business rules (or a partial unique index).

---

## Environment variables used

These files rely on `.env` values you already use across the project:

- `MONGODB_URI` (used by your DB client via `backend/app/core/config.py`)
- `MONGODB_DB` (database name)
- `MONGODB_USER_PLANS_COLLECTION` (collection name for user plans)

---

## Files

### 1) `user_plan_model.py`
**Purpose**
- Defines the Pydantic models and enums for the `user_plans` collection.
- Ensures API payloads and DB documents have a consistent shape.

**Key components**
- `PlanStatus`: `active`, `paused`, `completed`, `abandoned`
- `PlanSwap`: an exercise replacement `{ from_exercise_id, to_exercise_id }`
- `PlanProgress`: simple counters (completed/planned/percent)
- `PlanOverrides`: flexible “only what differs from template”
- `UserPlanBase/Create/Update/InDB/Public`: request + DB + response models

**What it does NOT do**
- Does not generate workouts or compute a schedule.
- Does not choose a plan based on survey logic.
- Does not call MongoDB (models only).

---

### 2) `user_plan_collection.py`
**Purpose**
- Implements the async Motor CRUD functions and common queries for `user_plans`.
- Creates indexes for common access patterns.

**Key functions**
- `ensure_user_plan_indexes()`
  - Creates indexes:
    - `user_id`
    - `(user_id, status)`
- `create_user_plan(plan: UserPlanCreate) -> UserPlanInDB`
  - Inserts a plan document
  - Converts `user_id`/`survey_id` into real ObjectIds for storage
  - Sets `created_at` / `updated_at`
- `get_user_plan_by_id(plan_id: str)`
- `list_user_plans_for_user(user_id: str)`
- `get_active_user_plan_for_user(user_id: str)`
- `update_user_plan(plan_id: str, patch: UserPlanUpdate)`
  - Uses dot-notation updates for nested fields (like progress/overrides)
- `delete_user_plan(plan_id: str)` (hard delete)

**What it does NOT do**
- Does not assign a plan based on survey answers.
- Does not enforce “one active plan per user” (unless you add logic/indexes later).
- Does not validate template existence.

---

### 3) `user_plan_schema.py`
**Purpose**
- Defines a MongoDB `$jsonSchema` validator for the `user_plans` collection.
- Prevents invalid writes at the database layer.

**Key components**
- `USER_PLAN_VALIDATOR`: schema rules for fields like:
  - `user_id` must be `objectId`
  - `template_plan_id` must be `string`
  - `status` must be one of the allowed enum values
  - `progress` must have expected numeric fields
  - `swaps` must contain `{from_exercise_id, to_exercise_id}`
  - `overrides.data` is flexible (object)

**Function**
- `apply_user_plan_schema_validation(validation_level="moderate", validation_action="error")`
  - Uses `collMod` to apply validator to existing collection
  - Creates the collection if it doesn’t exist

**What it does NOT do**
- Does not generate workouts.
- Does not pick a plan.
- Does not ensure referential integrity (MongoDB doesn’t enforce foreign keys).

---

### 4) `__init__.py`
**Purpose**
- Makes the folder easy to import by re-exporting:
  - models/enums
  - collection CRUD helpers
  - schema validation function

**What it does NOT do**
- No logic, no DB operations, no plan selection.

---

### 5) `seed_user_plans.py` (optional seed script)
**Purpose**
- Inserts sample `user_plans` documents for testing/dev.
- Updates each user’s `active_plan_id` to point at the seeded plan.

**How it works**
- Looks up users by email in `users`
- Uses `users.latest_survey_id` as the plan’s `survey_id` when present
- Upserts a plan doc using a stable match filter (idempotent seed runs)
- Updates `users.active_plan_id`

**What it does NOT do**
- Does not automatically choose a plan using survey rules (it’s hardcoded).
- Does not generate daily workouts.

**Run**
```bash
python -m backend.app.database.schemas.user_plans.seed_user_plans