# workout_templates

This folder contains the **source-of-truth template definitions** for workout plan templates and the tooling to **seed/upsert** those templates into MongoDB.

These templates represent **generic programs** (ex: “2-Day Upper/Lower”, “3-Day Push/Pull/Legs”) that your application can later use as the starting point for creating a **user-specific plan** (stored elsewhere, like `user_plans`).

---

## Files Overview

### `workout_plans.py`

**What it does**
- Defines a Python list of workout plan templates (ex: `WORKOUT_TEMPLATES`).
- Each template is a **static, reusable definition** of a plan structure:
  - `workout_plan_id` (your stable identifier)
  - `name`
  - `days_per_week`
  - `version`
  - `schedule` (the day-by-day focus, like Push/Pull/Legs/Cardio)
  - `description`

**What it does NOT do**
- Does **not** assign plans to users.
- Does **not** generate the specific workouts/exercises for each day.
- Does **not** track user progress, completion, or history.
- Does **not** store per-user customizations (swaps, overrides, schedule changes).
- Does **not** connect to MongoDB or perform any database writes.

This file is intentionally “data only” so it remains easy to review, diff, and expand over time.

---

### `__init__.py`

**What it does**
- Acts as an **aggregator entry point** for this folder.
- Re-exports the template list in a consistent way so other scripts can import from the folder cleanly.

Example import pattern:
- `from backend.app.database.schemas.workout_templates import ALL_WORKOUT_TEMPLATES`

This makes the rest of your codebase independent of which file(s) the templates live in.

**What it does NOT do**
- Does **not** define template data itself (it just imports it).
- Does **not** seed anything into the database.
- Does **not** contain business logic for plan selection or plan assignment.

This is mainly here for organization and future expansion (ex: if you later split templates into multiple files).

---

### `seed_workout_plans.py`

**What it does**
- Connects to MongoDB using environment variables from `.env`.
- Ensures a **unique index** exists on `workout_plan_id`.
- Performs a bulk **upsert**:
  - If a plan with the same `workout_plan_id` exists → it updates the document.
  - If it doesn’t exist → it inserts a new document.
- Prints a simple summary (inserted/updated/matched) after seeding.

This script is meant to be run manually during development (or as part of a deployment/bootstrapping step) to ensure MongoDB contains the latest template definitions.

**What it does NOT do**
- Does **not** create a user plan instance (that belongs in `user_plans`).
- Does **not** generate workouts/exercise lists for each template day.
- Does **not** validate user survey responses or decide which plan is “best” for a user.
- Does **not** delete plans that were removed from the Python list (it only upserts what exists).
- Does **not** manage relationships to other collections (like exercises) beyond storing the template document itself.

---

## Environment Variables

The seeding script expects these environment variables to exist:

- `MONGODB_URI` — MongoDB connection string
- `MONGODB_DB` — Database name
- `MONGODB_WORKOUT_TEMPLATE_COLLECTION` — Collection name to store workout templates

Example:
```bash
MONGODB_WORKOUT_TEMPLATE_COLLECTION=workout_templates