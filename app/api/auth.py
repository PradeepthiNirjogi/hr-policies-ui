from fastapi import APIRouter, HTTPException, status, Header, Depends
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from typing import Optional
from urllib.parse import urlencode
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.schemas.auth_schema import TokenData, UserResponse, LoginResponse
from app.services.auth_service import auth_service
from app.core.config import settings
from app.api.dependencies import get_db
from app.database.models import User


# Schema for login request (frontend_url only)
class LoginRequest(BaseModel):
    frontend_url: str

auth_router = APIRouter(tags=["Authentication"])


@auth_router.post("/auth/login")
async def login(request: LoginRequest):
    """
    Generate Microsoft OAuth URL for authentication.
    """
    print("==== /auth/login API HIT ====")
    print(f"Received Frontend URL: {request.frontend_url}")
    
    # Encode frontend URL in state so we can retrieve it in callback
    import json
    from urllib.parse import quote
    state_data = {"frontend_url": request.frontend_url}
    state = quote(json.dumps(state_data))
    
    params = {
        "client_id": settings.AZURE_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": settings.REDIRECT_URI,  # Backend callback URL
        "response_mode": "query",
        "scope": "openid profile email User.Read",
        "state": state,
        "prompt": "select_account",  # Force account selection
    }
    
    auth_url = f"https://login.microsoftonline.com/{settings.AZURE_TENANT_ID}/oauth2/v2.0/authorize?" + urlencode(params)
    
    print(f"Generated auth URL: {auth_url}")
    print(f"Backend redirect_uri: {settings.REDIRECT_URI}")
    print(f"State (with frontend_url): {state}")
    
    return {"auth_url": auth_url}



@auth_router.get("/auth/callback")
async def microsoft_callback(code: str = None, state: str = None):
    print("=" * 80)
    print("🔵 CALLBACK ENDPOINT HIT!")
    print(f"Code: {code[:50] if code else 'None'}...")
    print(f"State: {state}")
    print("=" * 80)
    
    if not code or not state:
        print("❌ Missing code or state")
        raise HTTPException(status_code=400, detail="Missing code or state")
    
    try:
        # Exchange code for access token (using same redirect_uri as authorization)
        print("🔄 Exchanging code for token...")
        token = auth_service.exchange_code_for_token(code, redirect_uri=settings.REDIRECT_URI)
        print(f"✅ Token received: {list(token.keys())}")

        access_token = token.get("access_token")
        
        if not access_token:
            print("❌ No access token in response")
            raise HTTPException(status_code=400, detail="Access token not found")

        # Get user profile from Graph API and verify in database
        print("🔄 Getting user profile...")
        user_data = auth_service.get_user_profile_from_token(access_token)
        
        # Decode frontend URL from state
        print("🔄 Decoding state...")
        state_data = auth_service.decode_state(state)
        print(f"State decoded: {state_data}")
        
        frontend_url = state_data.get("frontend_url")
        if not frontend_url:
            print("❌ No frontend_url in state")
            raise HTTPException(status_code=400, detail="Frontend URL missing in state")

        # Check if user_data contains an error
        if "error" in user_data:
            print(f"❌ {user_data['error']}: {user_data['error_description']}")
            error_redirect = f"{frontend_url}/callback?error={user_data['error']}&error_description={auth_service.encode_user_data({'message': user_data['error_description']})}"
            print(f"🔀 Redirecting to error page: {error_redirect[:100]}...")
            return RedirectResponse(url=error_redirect)
        
        # Success - redirect to dashboard with user data
        print(f"✅ User authenticated: {user_data.get('email', 'no email')}")
        redirect_url = f"{frontend_url}/dashboard?user_data={auth_service.encode_user_data(user_data)}"
        print(f"✅ Redirecting to: {redirect_url[:100]}...")
        return RedirectResponse(url=redirect_url)
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ ERROR in callback: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Callback error: {str(e)}")

@auth_router.get("/user/profile", response_model=UserResponse)
async def get_user_profile(
    db: Session = Depends(get_db),
    access_token: Optional[str] = None,
    authorization: Optional[str] = Header(None)
):
    """
    Get current user profile using JWT authentication.
    Accepts JWT token via query parameter or Authorization header.
    """
    # Get token from query parameter or Authorization header
    token = access_token
    if not token and authorization:
        # Extract token from "Bearer <token>" format
        if authorization.startswith("Bearer "):
            token = authorization[7:]

    if not token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="JWT token required (via query parameter or Authorization header)"
        )

    try:
        # Verify JWT token and get user email
        user_email = auth_service.verify_token(token)

        # Case-insensitive email search
        user = db.query(User).filter(
            func.lower(User.email) == func.lower(user_email)
        ).first()

        if not user:
            # Try matching user_principal_name as fallback
            user = db.query(User).filter(
                func.lower(User.user_principal_name) == func.lower(user_email)
            ).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User not found: {user_email}"
            )

        # Construct user response (matching UserResponse schema with camelCase)
        return {
            "id": user.id,
            "displayName": user.display_name,
            "userPrincipalName": user.user_principal_name or user.email,
            "givenName": user.given_name,
            "surname": user.surname,
            "mail": user.email,
            "jobTitle": user.job_title,
            "officeLocation": user.office_location,
            "mobilePhone": user.mobile_phone,
            "preferredLanguage": user.preferred_language
        }

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print(f"❌ Error fetching user profile: {type(e).__name__}: {e}")
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch user profile: {str(e)}"
        )

@auth_router.get("/get-user-data", response_model=UserResponse)
async def get_user_data_from_microsoft_token(
    microsoft_token: Optional[str] = None,
    authorization: Optional[str] = Header(None)
):
    """
    Get user profile from Microsoft access token.
    Accepts Microsoft token via query parameter or Authorization header.
    """
    # Get token from query parameter or Authorization header
    token = microsoft_token
    if not token and authorization:
        # Extract token from "Bearer <token>" format
        if authorization.startswith("Bearer "):
            token = authorization[7:]
    
    if not token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="microsoft_token query parameter or Authorization header is required"
        )
    
    try:
        # Use the Microsoft access token to fetch user profile and verify in database
        user_data = auth_service.get_user_profile_from_token(token)
        
        # Check if error occurred
        if isinstance(user_data, dict) and "error" in user_data:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=user_data.get("error_description", "User not authorized")
            )
        
        if not user_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Return user profile as Pydantic model
        return user_data

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch user profile: {str(e)}"
        )

@auth_router.post("/get-user-data", response_model=UserResponse)
async def get_user_data_from_token_post(data: TokenData):
    """
    Legacy POST endpoint: get Microsoft user profile from access token.
    """
    try:
        # Use the access token to fetch user profile and verify in database
        user_data = auth_service.get_user_profile_from_token(data.access_token)
        
        # Check if error occurred
        if isinstance(user_data, dict) and "error" in user_data:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=user_data.get("error_description", "User not authorized")
            )
        
        if not user_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Return user profile as Pydantic model
        return user_data

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch user profile: {str(e)}"
        )

