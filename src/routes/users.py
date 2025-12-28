import cloudinary
import cloudinary.uploader
from fastapi import (
    APIRouter,
    Depends,
    Path,
    Query,
    UploadFile,
    File,
)
from fastapi_limiter.depends import RateLimiter
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.db import get_db
from src.entity.models import User
from src.schemas.user import UserResponse
from src.services.auth import auth_service
from src.conf.config import config
from src.repository import users as repositories_users

router = APIRouter(prefix="/users", tags=["users"])
cloudinary.config(
    cloud_name=config.CLD_NAME,
    api_key=config.CLD_API_KEY,
    api_secret=config.CLD_API_SECRET,
    secure=True,
)


@router.get("/me", response_model=UserResponse)
async def get_current_user(user: User = Depends(auth_service.get_current_user)):
    """
    Retrieve the current authenticated user's information.
    :param user: Current authenticated user
    :type user: User
    :return: User object of the current authenticated user
    :rtype: UserResponse
    """
    return user


@router.patch("/avatar", response_model=UserResponse)
async def get_current_user(
    file: UploadFile = File(),
    user: User = Depends(auth_service.get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update the avatar of the current authenticated user.
    
    :param file: Uploaded avatar file
    :type file: UploadFile
    :param user: Current authenticated user
    :type user: User
    :param db: Asynchronous database session
    :type db: AsyncSession
    :return: Updated user object with new avatar URL
    :rtype: UserResponse
    """
    public_id = f"contacts_app/{user.email}"
    res = cloudinary.uploader.upload(file.file, public_id=public_id, owerite=True)
    print(res)
    res_url = cloudinary.CloudinaryImage(public_id).build_url(
        width=250, height=250, crop="fill", version=res.get("version")
    )
    user = await repositories_users.update_avatar_url(user.email, res_url, db)
    return user
