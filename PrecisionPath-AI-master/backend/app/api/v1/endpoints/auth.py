from fastapi import Depends, APIRouter, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
from typing import Any

from ....core.security import (
    verify_password,
    create_access_token,
    get_current_user
)
from ....core.config import settings
from ....models.user import User
from ....schemas.auth import Token, LoginRequest
from ....schemas.user import User as UserSchema

router = APIRouter()

@router.post("/login", response_model=Token)
async def login(form_data: LoginRequest) -> Any:
    """
    OAuth2 compatible token login, get an access token for future requests
    """
    user = await User.get_by_email(form_data.email)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Inactive user",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    # Create access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=user.id, expires_delta=access_token_expires
    )
    
    # Return token and user data
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "firstName": user.first_name,
            "lastName": user.last_name,
            "role": user.role
        }
    }

@router.post("/verify-token", response_model=UserSchema)
async def verify_token(current_user: User = Depends(get_current_user)) -> Any:
    """
    Verify authentication token and return user data
    """
    return {
        "id": current_user.id,
        "email": current_user.email,
        "first_name": current_user.first_name,
        "last_name": current_user.last_name,
        "is_active": current_user.is_active,
        "role": current_user.role,
        "created_at": current_user.created_at,
        "updated_at": current_user.updated_at
    }

@router.post("/reset-password-request")
async def reset_password_request(email: str) -> Any:
    """
    Password recovery email
    """
    user = await User.get_by_email(email)
    if not user:
        # Don't reveal that the user doesn't exist
        return {"msg": "Password reset email sent"}
    
    # TODO: Implement password reset email logic
    # This would generate a token and send an email with reset instructions
    
    return {"msg": "Password reset email sent"}
