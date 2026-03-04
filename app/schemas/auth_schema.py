from pydantic import BaseModel, EmailStr
from typing import List, Optional

class TokenData(BaseModel):
    access_token: str

class UserResponse(BaseModel):
    id: str
    displayName: str
    userPrincipalName: str
    givenName: Optional[str] = None
    surname: Optional[str] = None
    mail: Optional[EmailStr] = None
    jobTitle: Optional[str] = None
    mobilePhone: Optional[str] = None
    officeLocation: Optional[str] = None
    preferredLanguage: Optional[str] = None
    businessPhones: Optional[List[str]] = []

    model_config = {"from_attributes": True}  # Pydantic V2

class LoginResponse(BaseModel):
    redirect_url: str

class CallbackResponse(BaseModel):
    user: UserResponse

# New schemas for email and password verification
class EmailCheckRequest(BaseModel):
    email: EmailStr

class EmailCheckResponse(BaseModel):
    exists: bool

class PasswordVerifyRequest(BaseModel):
    email: EmailStr
    password: str

class PasswordVerifyResponse(BaseModel):
    valid: bool