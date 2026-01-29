# Exercises Folder (Database Seed Data)

This folder contains the **source exercise dataset** for the app. Each file represents a **muscle group (or category)** and exports a Python list of exercise dictionaries. These dictionaries are used to seed (upload) exercises into the MongoDB `exercises` collection.

> Location: `backend/app/database/schemas/exercises/`

---

## What this folder is for

- Provide a **single source of truth** for exercise definitions (IDs, names, instructions, tags, etc.).
- Keep exercise data **organized by muscle group** in separate files for maintainability.
- Support a simple workflow to **seed / upsert** exercises into MongoDB using a script.
- Make it easy to expand the dataset over time (add exercises, update metadata, add thumbnail URLs, etc.).

---

## What this folder is NOT for

- It is **not** responsible for generating workout plans.
- It does **not** assign exercises to users.
- It does **not** track completed workouts, sets, reps, weights, or history.
- It does **not** contain API routes, FastAPI endpoints, or UI logic.
- It is **not** a “live” data source—MongoDB is the live source after seeding.

---

## File Overview

### `__init__.py`
**What it does**
- Makes the folder a Python package so you can import from it.
- Imports each muscle group list and combines them into `ALL_EXERCISES`.
- Provides a single import target used by the seeding script.

**What it does NOT do**
- Does not connect to MongoDB.
- Does not insert or update data.
- Does not validate data beyond whatever structure you put in the lists.

---

### Muscle Group Data Files
Each of these files exports a variable named `EXERCISES`, which is a `list[dict]`.

#### `back.py`
Contains back-focused exercises (rows, pull-downs, pull-ups, etc.).

#### `chest.py`
Contains chest-focused exercises (bench press variations, fly variations, push-ups, etc.).

#### `shoulders.py`
Contains shoulder-focused exercises (overhead presses, lateral raises, rear delt work, etc.).

#### `biceps.py`
Contains biceps-focused exercises (curls, hammer curls, preacher curls, etc.).

#### `triceps.py`
Contains triceps-focused exercises (pushdowns, skull crushers, dips, etc.).

#### `core.py`
Contains core-focused exercises (planks, crunch variations, anti-rotation work, etc.).

#### `hamstrings.py`
Contains hamstring-focused exercises (hinges, hamstring curls, posterior-chain movements, etc.).

#### `quads.py`
Contains quad-focused exercises (squats, lunges, leg press, extensions, etc.).

#### `calves.py`
Contains calf-focused exercises (standing/seated raises, machine variations, etc.).

#### `cardio.py`
Contains cardio-focused exercises (treadmill, bike, rowing, intervals, bodyweight conditioning, etc.).

**What these files do**
- Store exercise definitions in a consistent schema.
- Keep the dataset readable and easy to edit.

**What these files do NOT do**
- They do not run code automatically.
- They do not load environment variables.
- They do not connect to MongoDB.
- They do not enforce uniqueness by themselves (that’s handled by MongoDB indexing / seed script logic).
- They do not validate that IDs or fields are correct—incorrect entries can exist unless you add validation elsewhere.

---

## Exercise Object Schema (Expected Shape)

Each exercise entry should follow the same structure:

```python
{
  "exercise_id": "barbell_bench_press",
  "name": "Barbell Bench Press",
  "instructions": "One-sentence description of how to do the movement.",
  "movement_type": "press",
  "primary_muscle_group": "chest",
  "secondary_muscle_groups": ["triceps", "shoulders"],
  "equipment": ["barbell", "bench", "plates"],
  "tags": ["upper_body", "press", "compound", "chest"],
  "exercise_tier": "pillar",              # pillar | accessory | isolation
  "thumbnail_url": ""                     # placeholder for future image URL
}