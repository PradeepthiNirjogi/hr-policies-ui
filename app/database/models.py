# app/database/models.py
from sqlalchemy import Column, String, Integer, DateTime, Boolean, JSON, func
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class User(Base):
    __tablename__ = "users_tbl"

    id = Column(String, primary_key=True, index=True)
    display_name = Column(String, nullable=False)
    given_name = Column(String, nullable=True)
    surname = Column(String, nullable=True)
    email = Column(String, unique=True, index=True, nullable=True)
    user_principal_name = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=True)  # Added password field
    job_title = Column(String, nullable=True)
    mobile_phone = Column(String, nullable=True)
    office_location = Column(String, nullable=True)
    preferred_language = Column(String, nullable=True)
    business_phones = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_active = Column(Boolean, default=True)


class OAuthToken(Base):
    __tablename__ = "oauth_tokens_tbl"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, nullable=False)
    access_token = Column(String, nullable=False)
    refresh_token = Column(String, nullable=True)
    expires_in = Column(Integer, nullable=True)
    scope = Column(String, nullable=True)
    token_type = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class AuthorizedUser(Base):
    __tablename__ = "authorized_users_tbl"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    is_active = Column(Boolean, default=True)
    role = Column(String(50), default="user")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())