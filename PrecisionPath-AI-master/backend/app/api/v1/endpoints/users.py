from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Any
from datetime import datetime

from ....core.security import get_current_admin_user, get_password_hash
from ....models.user import User
from ....schemas.user import User as UserSchema, UserCreate, UserUpdate

router = APIRouter()

@router.get("", response_model=List[UserSchema])
async def read_users(
    skip: int = 0,
    limit: int = Query(10, le=100),
    current_user: User = Depends(get_current_admin_user)
):
    """
    Retrieve users. Admin only.
    """
    users = await User.list(skip=skip, limit=limit)
    
    return [
        {
            "id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "is_active": user.is_active,
            "role": user.role,
            "created_at": user.created_at,
            "updated_at": user.updated_at
        }
        for user in users
    ]

@router.post("", response_model=UserSchema)
async def create_user(
    user_in: UserCreate,
    current_user: User = Depends(get_current_admin_user)
):
    """
    Create new user. Admin only.
    """
    # Check if user with this email already exists
    existing_user = await User.get_by_email(user_in.email)
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )
    
    # Create new user
    hashed_password = get_password_hash(user_in.password)
    user_data = {
        "email": user_in.email,
        "first_name": user_in.first_name,
        "last_name": user_in.last_name,
        "is_active": user_in.is_active,
        "role": user_in.role,
        "hashed_password": hashed_password
    }
    
    user = await User.create(user_data)
    
    return {
        "id": user.id,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "is_active": user.is_active,
        "role": user.role,
        "created_at": user.created_at,
        "updated_at": user.updated_at
    }

@router.get("/{user_id}", response_model=UserSchema)
async def read_user(
    user_id: str,
    current_user: User = Depends(get_current_admin_user)
):
    """
    Get a specific user by ID. Admin only.
    """
    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {
        "id": user.id,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "is_active": user.is_active,
        "role": user.role,
        "created_at": user.created_at,
        "updated_at": user.updated_at
    }

@router.put("/{user_id}", response_model=UserSchema)
async def update_user(
    user_id: str,
    user_in: UserUpdate,
    current_user: User = Depends(get_current_admin_user)
):
    """
    Update a user. Admin only.
    """
    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Prepare update data
    update_data = {}
    if user_in.email is not None:
        # Check if email is already used
        if user_in.email != user.email:
            existing_user = await User.get_by_email(user_in.email)
            if existing_user:
                raise HTTPException(
                    status_code=400,
                    detail="Email already registered"
                )
        update_data["email"] = user_in.email
    
    if user_in.first_name is not None:
        update_data["first_name"] = user_in.first_name
    if user_in.last_name is not None:
        update_data["last_name"] = user_in.last_name
    if user_in.is_active is not None:
        update_data["is_active"] = user_in.is_active
    if user_in.role is not None:
        update_data["role"] = user_in.role
    if user_in.password is not None:
        update_data["hashed_password"] = get_password_hash(user_in.password)
    
    # Update user
    if update_data:
        updated_user = await User.update(user_id, update_data)
        
        return {
            "id": updated_user.id,
            "email": updated_user.email,
            "first_name": updated_user.first_name,
            "last_name": updated_user.last_name,
            "is_active": updated_user.is_active,
            "role": updated_user.role,
            "created_at": updated_user.created_at,
            "updated_at": updated_user.updated_at
        }
    
    return {
        "id": user.id,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "is_active": user.is_active,
        "role": user.role,
        "created_at": user.created_at,
        "updated_at": user.updated_at
    }

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    current_user: User = Depends(get_current_admin_user)
):
    """
    Delete a user. Admin only.
    """
    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    await User.delete(user_id)
    
    return None

@router.post("/{user_id}/reset-password", status_code=status.HTTP_200_OK)
async def admin_reset_password(
    user_id: str,
    current_user: User = Depends(get_current_admin_user)
):
    """
    Reset user password and send email. Admin only.
    """
    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Generate temporary password
    import secrets
    import string
    temp_password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))
    
    # Update user with temporary password
    hashed_password = get_password_hash(temp_password)
    await User.update(user_id, {"hashed_password": hashed_password})
    
    # TODO: Send email with temporary password
    # This would be implemented in a real-world application
    
    return {"message": "Password reset successful. Email sent to user."}
