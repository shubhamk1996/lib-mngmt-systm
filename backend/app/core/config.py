from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from the environment or `.env`."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    secret_key: str = Field(min_length=32)
    admin_username: str = "admin"
    admin_password: str = Field(min_length=8)
    legacy_default_password: str = ""
    session_days: int = 14
    cookie_secure: bool = False
    upload_dir: str = "uploads"

    # Warning mails (leave smtp_host empty to switch them off)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    # Hosts that block SMTP (Railway Free/Hobby): send over HTTPS with Brevo instead
    brevo_api_key: str = ""

    # Fine payment: UPI ID for the QR code, and/or bank details
    upi_id: str = ""
    upi_name: str = "College Library"
    bank_name: str = ""
    bank_account_name: str = ""
    bank_account_number: str = ""
    bank_ifsc: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
