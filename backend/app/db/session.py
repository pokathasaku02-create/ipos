
# Import SQLAlchemy tools for creating database connections and sessions.
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.engine import URL

# Import the validated IPOS application settings.
from backend.app.core.config import settings


# ---------------------------------------------------------
# DATABASE CONNECTION URL
# ---------------------------------------------------------

# Construct the database URL using SQLAlchemy's URL.create().
# This safely handles special characters in the database password.
# It avoids manually concatenating credentials into a connection string.
DATABASE_URL = URL.create(
    drivername="mysql+pymysql",  # Use MySQL with the PyMySQL driver.
    username=settings.db_user,  # MySQL application account username.
    password=settings.db_password.get_secret_value(),  # Retrieve the protected password.
    host=settings.db_host,  # MySQL server hostname.
    port=settings.db_port,  # MySQL server port.
    database=settings.db_name,  # IPOS database name.
)


# ---------------------------------------------------------
# SQLALCHEMY DATABASE ENGINE
# ---------------------------------------------------------

# Create the SQLAlchemy engine.
# The engine manages connections between the backend and MySQL.
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,  # Check pooled connections before using them.
)


# ---------------------------------------------------------
# DATABASE SESSION FACTORY
# ---------------------------------------------------------

# Create a reusable factory for database sessions.
# Each API request can obtain its own database session.
SessionLocal = sessionmaker(
    bind=engine,  # Use the IPOS database engine.
    autocommit=False,  # Require explicit transaction commits.
    autoflush=False,  # Prevent automatic flushing before queries.
)
