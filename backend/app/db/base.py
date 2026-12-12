# Import DeclarativeBase, SQLAlchemy's foundation for ORM models.
from sqlalchemy.orm import DeclarativeBase


# Define the shared base class for all IPOS database models.
# Every SQLAlchemy model will inherit from this class.
# SQLAlchemy uses it to maintain the application's model metadata.
class Base(DeclarativeBase):
    pass
