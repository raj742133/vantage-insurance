"""
Authentication routes for user registration and login.
"""

import pyotp
import qrcode
import io
import base64
import requests
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Body
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests

from database import get_db
from models import User, UserRole
from schemas import UserCreate, UserResponse, Token, TwoFactorSetupResponse, TwoFactorVerify, GoogleLogin
from auth_utils import Hash, create_access_token, decode_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
from dependencies import get_current_user

router = APIRouter()



@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user.
    
    - **name**: User's full name
    - **email**: Valid email address (must be unique)
    - **password**: Password (minimum 8 characters)
    - **role**: User role (Admin or User, defaults to User)
    """
    # Log incoming registration request
    print(f"[REGISTER] Registration attempt: {user_data.email} ({user_data.name})")
    
    # Sanitize inputs
    email = user_data.email.strip().lower()
    
    # Check if email already exists
    result = await db.execute(select(User).where(User.email == email))
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Hash the password
    hashed_password = Hash.hash_password(user_data.password)
    
    # Create new user
    new_user = User(
        name=user_data.name.strip(),
        email=email,
        password_hash=hashed_password,
        role=user_data.role,
        avatar=user_data.avatar
    )
    
    try:
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)
    except Exception as e:
        await db.rollback()
        # Check for integrity error (duplicate entry)
        if "unique constraint" in str(e).lower():
             raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        print(f"Registration error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to register user. Please try again."
        )
    
    return new_user


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """
    OAuth2 compatible token login.
    
    - **username**: User's email address (OAuth2 spec uses 'username' field)
    - **password**: User's password
    
    Returns a JWT access token that expires in 30 minutes.
    """
    # OAuth2 spec uses 'username' field, but we use email
    email = form_data.username
    
    # Find user by email
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    
    # Verify user exists and password is correct
    if not user or not Hash.verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    # Check 2FA
    if user.is_2fa_enabled:
        # Create temporary token restricted to 2FA verification
        temp_token = create_access_token(
            data={"user_id": user.id, "email": user.email, "scope": "2fa_pending"},
            expires_delta=timedelta(minutes=5)
        )
        return {"access_token": None, "token_type": None, "is_2fa_required": True, "temp_token": temp_token}

    access_token = create_access_token(
        data={"user_id": user.id, "email": user.email, "scope": "full_access"},
        expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer", "is_2fa_required": False}


@router.post("/2fa/setup", response_model=TwoFactorSetupResponse)
async def setup_2fa(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate a new 2FA secret and QR code for the user.
    """
    # Generate secret
    secret = pyotp.random_base32()
    
    # Save secret to user (merge into current session to ensure persistence)
    # Since current_user might be from a different session (via dependency)
    user_in_db = await db.merge(current_user)
    user_in_db.two_factor_secret = secret
    await db.commit()
    
    # Generate URI
    uri = pyotp.totp.TOTP(secret).provisioning_uri(
        name=current_user.email,
        issuer_name="Vantage Insurance"
    )
    
    return {"secret": secret, "qr_uri": uri}


@router.post("/2fa/enable")
async def enable_2fa(
    verify_data: TwoFactorVerify,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Verify the code and enable 2FA for the user.
    """
    if not current_user.two_factor_secret:
        raise HTTPException(status_code=400, detail="2FA not set up. Request setup first.")
        
    totp = pyotp.TOTP(current_user.two_factor_secret)
    if not totp.verify(verify_data.code):
        raise HTTPException(status_code=400, detail="Invalid code")
        
    # Merge into current session to update
    user_in_db = await db.merge(current_user)
    user_in_db.is_2fa_enabled = True
    await db.commit()
    
    return {"message": "2FA enabled successfully"}


@router.post("/2fa/verify-login", response_model=Token)
async def verify_2fa_login(
    verify_data: TwoFactorVerify,
    db: AsyncSession = Depends(get_db)
):
    """
    Finish login process by verifying 2FA code with temp token.
    """
    if not verify_data.temp_token:
        raise HTTPException(status_code=400, detail="Missing temporary token")
        
    # Decode temp token
    payload = decode_access_token(verify_data.temp_token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid temporary token")
        
    if payload.get("scope") != "2fa_pending":
        raise HTTPException(status_code=401, detail="Invalid token scope")
        
    email = payload.get("email")
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
        
    if not user.two_factor_secret:
         raise HTTPException(status_code=400, detail="2FA not configured for this user")
         
    totp = pyotp.TOTP(user.two_factor_secret)
    # 2FA code verification
    if not totp.verify(verify_data.code):
        raise HTTPException(status_code=400, detail="Invalid 2FA code")
        
    # Generate full access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"user_id": user.id, "email": user.email, "scope": "full_access"},
        expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer", "is_2fa_required": False}


@router.post("/google", response_model=Token)
async def google_login(
    login_data: GoogleLogin,
    db: AsyncSession = Depends(get_db)
):
    try:
        # Verify the ID token
        id_info = id_token.verify_oauth2_token(
            login_data.token, 
            google_requests.Request(), 
            audience=None  # We accept any audience since we don't have the client ID here yet
        )

        email = id_info.get("email")
        if not email:
            raise HTTPException(status_code=400, detail="Google token does not contain email")

        # Check if user exists
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if not user:
            # Create new user automatically (Sign Up)
            name = id_info.get("name") or email.split("@")[0]
            avatar = id_info.get("picture")
            
            # Create a random password hash since they use Google
            random_password = base64.b64encode(pyotp.random_base32().encode()).decode()
            hashed_password = Hash.bcrypt(random_password)
            
            user = User(
                name=name,
                email=email,
                password_hash=hashed_password,
                role=UserRole.USER,  # Default to User role as requested
                avatar=avatar,
                notifications_enabled=True
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)

        # Check 2FA (if they enabled it in our system)
        if user.is_2fa_enabled:
            temp_token = create_access_token(
                data={"user_id": user.id, "email": user.email, "scope": "2fa_pending"},
                expires_delta=timedelta(minutes=5)
            )
            return {"access_token": None, "token_type": None, "is_2fa_required": True, "temp_token": temp_token}

        # Generate access token
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"user_id": user.id, "email": user.email, "scope": "full_access"},
            expires_delta=access_token_expires
        )
        
        return {"access_token": access_token, "token_type": "bearer", "is_2fa_required": False}

    except ValueError as e:
        raise HTTPException(status_code=401, detail=f"Invalid Google token: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Google login failed: {str(e)}")


@router.post("/refresh", response_model=Token)
async def refresh_token(
    current_user: User = Depends(get_current_user),
):
    """
    Refresh an existing JWT token.

    Accepts a valid (non-expired) token and returns a fresh one
    with a new expiration window.
    """
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"user_id": current_user.id, "email": current_user.email},
        expires_delta=access_token_expires,
    )
    return {"access_token": access_token, "token_type": "bearer"}
