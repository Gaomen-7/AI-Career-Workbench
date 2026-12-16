"""SQLAlchemy 2.0 declarative base for all ORM entities.

migrations/env.py will bind target_metadata to Base.metadata in T1.3;
T1.1 only defines the base and the entity registrations.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base shared by all P1+ ORM entities."""
