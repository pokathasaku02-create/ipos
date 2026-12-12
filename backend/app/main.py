# Import FastAPI to create and manage the IPOS REST API.
from fastapi import FastAPI, HTTPException

# Import text() to safely construct SQL statements for SQLAlchemy.
from sqlalchemy import text

# Import the shared SQLAlchemy database engine.
from backend.app.db.session import engine

# Import the authentication router.
from backend.app.api.auth import router as auth_router
from backend.app.api.reports import router as reports_router
from backend.app.api.admin import router as admin_router


# ---------------------------------------------------------
# FASTAPI APPLICATION CONFIGURATION
# ---------------------------------------------------------

# Create the main FastAPI application instance.
# This object registers API endpoints and manages the application.
app = FastAPI(
    title="Integrated Police Operations System",
    description="Backend API for the Lesotho Mounted Police Service.",
    version="0.1.0",
)


# ---------------------------------------------------------
# REGISTER API ROUTERS
# ---------------------------------------------------------

# Register the authentication router.
# Its prefix makes the login endpoint available at /auth/login.
app.include_router(auth_router)
app.include_router(reports_router)
app.include_router(admin_router)


# ---------------------------------------------------------
# APPLICATION HEALTH ENDPOINT
# ---------------------------------------------------------

# Register an HTTP GET endpoint at /health.
# This endpoint checks whether the IPOS API application is running.
@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:

    # Return a simple response confirming application availability.
    # This endpoint does not require a database connection.
    return {
        "status": "healthy",
        "application": "IPOS",
    }


# ---------------------------------------------------------
# DATABASE HEALTH ENDPOINT
# ---------------------------------------------------------

# Register an HTTP GET endpoint at /health/database.
# This endpoint checks whether the application can communicate with MySQL.
@app.get("/health/database", tags=["Health"])
def database_health_check() -> dict[str, str]:

    try:
        # Open a connection using the shared SQLAlchemy engine.
        # The context manager ensures the connection is released afterwards.
        with engine.connect() as connection:

            # Execute a harmless query to verify database communication.
            # SELECT 1 does not insert, update, or delete any records.
            connection.execute(text("SELECT 1"))

        # Return a successful response when the database is reachable.
        return {
            "status": "healthy",
            "database": "connected",
        }

    except Exception:
        # Do not expose database credentials, connection details,
        # or internal exception messages to API clients.
        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "database": "unavailable",
            },
        )
