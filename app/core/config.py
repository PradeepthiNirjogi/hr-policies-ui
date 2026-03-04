from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # Project Settings
    PROJECT_NAME: str = "FastAPI Microsoft OAuth"
    API_V1_STR: str = "/api/v1"

    # JWT Configuration
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_HOURS: int = 24

    # Allowed email domains for authentication
    ALLOWED_EMAIL_DOMAINS: str = "bilvantis.io"

    # Microsoft Azure OAuth Configuration
    AZURE_TENANT_ID: str
    AZURE_CLIENT_ID: str
    AZURE_CLIENT_SECRET: str = ""
    MICROSOFT_GRAPH_API: str = "https://graph.microsoft.com/v1.0"
    REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/callback"

    # Database Configuration
    DATABASE_URL: str

    # CORS Origins
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:3001,http://127.0.0.1:3000,http://127.0.0.1:3001"

    class Config:
        env_file = ".env"
        case_sensitive = True

    @property
    def allowed_domains_list(self) -> List[str]:
        """Parse ALLOWED_EMAIL_DOMAINS from comma-separated string to list"""
        return [domain.strip() for domain in self.ALLOWED_EMAIL_DOMAINS.split(",")]

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS_ORIGINS from comma-separated string to list"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    @property
    def microsoft_authorize_url(self) -> str:
        """Generate Microsoft authorize URL from tenant ID"""
        return f"https://login.microsoftonline.com/{self.AZURE_TENANT_ID}/oauth2/v2.0/authorize"

    @property
    def microsoft_token_url(self) -> str:
        """Generate Microsoft token URL from tenant ID"""
        return f"https://login.microsoftonline.com/{self.AZURE_TENANT_ID}/oauth2/v2.0/token"


settings = Settings()
