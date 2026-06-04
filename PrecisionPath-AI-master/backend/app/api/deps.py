from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from typing import Generator

from ..core.config import settings
from ..core.security import get_current_user, get_current_admin_user
from ..core.database import get_database
from ..models.user import User

# Database dependency
async def get_db() -> Generator:
    """
    Get database connection
    """
    db = await get_database()
    try:
        yield db
    finally:
        pass  # MongoDB doesn't require explicit connection closing
