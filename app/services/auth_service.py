# app/services/auth_service.py
from sqlalchemy.orm import Session
from urllib.parse import urlencode, quote
import requests
from fastapi import HTTPException
import json
import jwt
from datetime import datetime, timedelta
from app.core.config import settings
from app.database.models import User, AuthorizedUser
from app.database.connection import SessionLocal


class AuthService:
    @staticmethod
    def create_user(db: Session, user: User) -> User:
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def create_access_token(user_email: str) -> str:
        """Create JWT access token"""
        expire = datetime.utcnow() + timedelta(hours=settings.JWT_ACCESS_TOKEN_EXPIRE_HOURS)
        to_encode = {"email": user_email, "exp": expire}
        encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
        return encoded_jwt

    @staticmethod
    def verify_token(token: str) -> str:
        """Verify JWT token and return user email"""
        try:
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
            email = payload.get("email")
            print("Email: {email}")
            if email is None:
                raise HTTPException(status_code=401, detail="Invalid token: no email in payload")
            return email
        except HTTPException:
            raise
        except Exception as e:
            print("❌ Token verification error: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            raise HTTPException(status_code=401, detail=f"Token verification failed: {str(e)}")

    @staticmethod
    def get_user_by_email(db: Session, email: str) -> User:
        return db.query(User).filter(User.email == email).first()

    @staticmethod
    def check_email_exists(email: str) -> bool:
        """Check if email exists in database"""
        db = SessionLocal()
        try:
            # Only check basic user fields, not password_hash
            user = db.query(User.id, User.email).filter(User.email == email).first()
            return user is not None
        except Exception as e:
            print(f"Database error checking email: {e}")
            return False
        finally:
            db.close()

    @staticmethod
    def authenticate_user(email: str, password: str) -> bool:
        """Authenticate user with email and password"""
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.email == email).first()
            if not user or not user.password_hash:
                return False
            
            # Import passlib for password verification
            from passlib.context import CryptContext
            pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
            
            return pwd_context.verify(password, user.password_hash)
        except Exception as e:
            print(f"Error authenticating user: {e}")
            return False
        finally:
            db.close()

    @staticmethod
    def get_authorization_url(frontend_url: str) -> str:
        """
        Generate Microsoft OAuth authorization URL that goes directly to login page.
        """
        # Create state object with frontend_url
        state_data = {"frontend_url": frontend_url}
        state_json = json.dumps(state_data)
        
        # Use tenant-specific endpoint (required for single-tenant apps)
        authorize_url = f"https://login.microsoftonline.com/{settings.AZURE_TENANT_ID}/oauth2/v2.0/authorize"
        
        params = {
            "client_id": settings.AZURE_CLIENT_ID,
            "response_type": "code",
            "redirect_uri": settings.REDIRECT_URI,
            "response_mode": "query",
            "scope": "openid profile email offline_access User.Read",
            "state": state_json,  # Don't quote here, urlencode will handle it
            "prompt": "login"  # Force login page, skip account selection
        }
        
        auth_url = f"{authorize_url}?{urlencode(params)}"
        print(f"Generated Microsoft OAuth URL: {auth_url}")
        return auth_url

    @staticmethod
    def exchange_code_for_token(code: str, redirect_uri: str = None) -> dict:
        """
        Exchange the authorization code for an access token from Microsoft.
        """
        # Use tenant-specific endpoint (required for single-tenant apps)
        token_url = f"https://login.microsoftonline.com/{settings.AZURE_TENANT_ID}/oauth2/v2.0/token"
        
        # Use provided redirect_uri or fall back to settings
        if redirect_uri is None:
            redirect_uri = settings.REDIRECT_URI
        
        data = {
            "client_id": settings.AZURE_CLIENT_ID,
            "scope": "openid profile email offline_access User.Read",
            "code": code,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
            "client_secret": settings.AZURE_CLIENT_SECRET,
        }

        headers = {
            "Content-Type": "application/x-www-form-urlencoded"
        }

        response = requests.post(token_url, data=data, headers=headers)
        if response.status_code != 200:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to exchange code for token: {response.text}"
            )

        token_data = response.json()
        print(f"Received token data: {token_data}")  # Log full response
        return token_data

    @staticmethod
    def get_user_profile_from_access_token(token: str) -> dict:
        """
        Fetch user profile from Microsoft Graph API using access token.
        """
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{settings.MICROSOFT_GRAPH_API}/me", headers=headers)
        if response.status_code != 200:
            raise Exception(f"Failed to fetch user profile: {response.text}")
        return response.json()

    @staticmethod
    def decode_state(state: str) -> dict:
        """
        Decode state parameter from OAuth callback.
        """
        from urllib.parse import unquote
        try:
            # Try to parse as JSON first
            state_data = json.loads(unquote(state))
            return state_data
        except json.JSONDecodeError:
            # Fallback to simple string (legacy support)
            frontend_url = unquote(state)
            return {"frontend_url": frontend_url}

    @staticmethod
    def encode_user_data(user_data: dict) -> str:
        """
        Encode user data to pass as query parameter to frontend.
        """
        return quote(json.dumps(user_data))

    @staticmethod
    def get_user_profile_from_token(access_token: str) -> dict:
        """
        Get user profile from Microsoft Graph API using access token and verify in database.
        """
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        # Get user profile from Microsoft Graph API
        response = requests.get("https://graph.microsoft.com/v1.0/me", headers=headers)
        if response.status_code != 200:
            raise HTTPException(status_code=401, detail="Invalid Microsoft token")
        
        data = response.json()
        user_email = data.get("mail") or data.get("userPrincipalName")
        
        print(f"📧 Microsoft mail field: {data.get('mail')}")
        print(f"📧 Microsoft userPrincipalName: {data.get('userPrincipalName')}")
        
        if not user_email:
            raise HTTPException(status_code=400, detail="Could not extract user email from Microsoft response")
        
        # Check if user exists in our database
        db = SessionLocal()
        try:
            # Check email domain
            email_domain = user_email.split("@")[1] if "@" in user_email else ""
            allowed_domains = settings.allowed_domains_list
            
            print(f"📧 Email: {user_email}")
            print(f"🏢 Domain: {email_domain}")
            print(f"✅ Allowed domains: {allowed_domains}")
            
            if email_domain not in allowed_domains:
                print(f"❌ Domain '{email_domain}' not in allowed domains")
                return {
                    "error": "unauthorized_domain",
                    "error_description": f"Domain {email_domain} is not authorized to access this system",
                    "email": user_email
                }
            
            # Check if user exists in database
            all_users = db.query(User.email, User.user_principal_name).all()
            print(f"📊 Database emails: {[u.email for u in all_users]}")
            print(f"📊 Database UPNs: {[u.user_principal_name for u in all_users]}")
            
            user = db.query(User).filter(User.email == user_email).first()
            
            # Also try matching by userPrincipalName if email match fails
            if not user:
                user = db.query(User).filter(User.user_principal_name == user_email).first()
            
            if not user:
                print(f"❌ User NOT FOUND. Microsoft returned:")
                print(f"   - mail: {data.get('mail')}")
                print(f"   - userPrincipalName: {data.get('userPrincipalName')}")
                return {
                    "error": "user_not_found",
                    "error_description": "User not authorized to access this system",
                    "email": user_email
                }
            
            # User exists in database - grant access
            # Create JWT token for the user using the email from database (preserves case)
            jwt_token = AuthService.create_access_token(user.email)
            print(f"✅ JWT token created for user: {user.email}")
            
            # Return user profile with JWT token
            return {
                "id": user.id,
                "display_name": user.display_name,
                "email": user.email,
                "given_name": user.given_name,
                "surname": user.surname,
                "job_title": user.job_title,
                "office_location": user.office_location,
                "mobile_phone": user.mobile_phone,
                "preferred_language": user.preferred_language,
                "is_active": user.is_active,
                "access_token": jwt_token  # Include JWT token
            }
        finally:
            db.close()


# Create the auth_service instance
auth_service = AuthService()