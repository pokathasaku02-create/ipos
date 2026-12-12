
# Import Path to locate the project's root directory.
from pathlib import Path

# Import Pydantic field validation and secret protection.
from pydantic import Field, SecretStr

# Import the settings management base class.
from pydantic_settings import BaseSettings, SettingsConfigDict


# Locate the project root directory.
# This allows the application to load the .env file from the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[3]


# Define the application's configuration settings.
class Settings(BaseSettings):

    # Configure how settings are loaded.
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # General application settings.
    app_name: str
    app_env: str
    app_debug: bool

    # Database connection settings.
    db_host: str
    db_port: int = Field(ge=1, le=65535)
    db_name: str
    db_user: str
    db_password: SecretStr

    # JWT authentication settings.
    jwt_secret_key: SecretStr
    jwt_algorithm: str
    access_token_expire_minutes: int = Field(gt=0)

    # Maximum number of consecutive failed login attempts.
    # The default policy permits five failed attempts.
    max_failed_login_attempts: int = Field(
        default=5,
        ge=1,
    )

    # Duration of an account lockout, measured in minutes.
    # The default policy locks an account for fifteen minutes.
    account_lockout_minutes: int = Field(
        default=15,
        gt=0,
    )


# Create the settings object used throughout the application.
settings = Settings()

