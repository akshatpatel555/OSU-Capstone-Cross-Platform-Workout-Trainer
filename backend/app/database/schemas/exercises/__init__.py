# backend/app/database/schemas/exercises/__init__.py
"""
Exercise aggregator
"""
from .back import EXERCISES as BACK
from .chest import EXERCISES as CHEST
from .shoulders import EXERCISES as SHOULDERS
from .biceps import EXERCISES as BICEPS
from .triceps import EXERCISES as TRICEPS
from .core import EXERCISES as CORE
from .hamstrings import EXERCISES as HAMSTRINGS
from .quads import EXERCISES as QUADS
from .calves import EXERCISES as CALVES
from .cardio import EXERCISES as CARDIO

ALL_EXERCISES = (
    BACK
    + CHEST
    + SHOULDERS
    + BICEPS
    + TRICEPS
    + CORE
    + HAMSTRINGS
    + QUADS
    + CALVES
    + CARDIO
)
