
# Generator typing support for the database session dependency.
from collections.abc import Generator

# SQLAlchemy database session type.
from sqlalchemy.orm import Session

# Import the shared session factory.
from backend.app.db.session import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """
    Provide a database session to a FastAPI request.

    A new session is created when the request starts.
    The session is provided to the endpoint.
    The session is always closed when the request finishes,
    including when an exception occurs.
    """

    # Create a new database session for this request.
    db = SessionLocal()

    try:
        # Make the session available to the requesting endpoint.
        yield db

    finally:
        # Release the session and its associated resources.
        # This executes even if the endpoint raises an exception.
        db.close()
