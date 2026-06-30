"""SQLAlchemy declarative base for ORM models.

This module provides the declarative base class used by all SQLAlchemy
ORM models in the application.
"""

from sqlalchemy.orm import declarative_base

Base = declarative_base()
