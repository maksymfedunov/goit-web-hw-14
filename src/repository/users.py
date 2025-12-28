from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from libgravatar import Gravatar

from src.database.db import get_db
from src.entity.models import User
from src.schemas.user import UserSchema


async def get_user_by_email(email: str, db: AsyncSession = Depends(get_db)):
    """
    Retrieve a user by their email.
    
    :param email: The email of the user to retrieve.
    :type email: str
    :param db: Asynchronous database session for executing queries.
    :type db: AsyncSession
    :return: User object if found, else None.
    :rtype: User | None
    """
    stmt = select(User).filter_by(email=email)
    user = await db.execute(stmt)
    user = user.scalar_one_or_none()
    return user


async def create_user(body: UserSchema, db: AsyncSession = Depends(get_db)):
    """
    Create a new user.
    
    :param body: Data for creating a new user.
    :type body: UserSchema
    :param db: Asynchronous database session for executing queries.
    :type db: AsyncSession
    :return: The created User object.
    :rtype: User
    """
    avatar = None
    try:
        g = Gravatar(body.email)
        avatar = g.get_image()
    except Exception as err:
        print(err)
    new_user = User(**body.model_dump(), avatar=avatar)
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user


async def update_token(user: User, token: str | None, db: AsyncSession):
    """
    Update the user's refresh token.
    
    :param user: The User object to update.
    :type user: User
    :param token: The new refresh token.
    :type token: str | None
    :param db: Asynchronous database session for executing queries.
    :type db: AsyncSession
    :return: None
    :rtype: None
    """
    user.refresh_token = token
    await db.commit()


async def confirmed_email(email: str, db: AsyncSession) -> None:
    """
    Confirm the user's email.
    
    :param email: The email of the user to confirm.
    :type email: str
    :param db: Asynchronous database session for executing queries.
    :type db: AsyncSession
    :return: None
    :rtype: None
    """
    user = await get_user_by_email(email, db)
    user.confirmed = True
    await db.commit()


async def update_avatar_url(email: str, url: str | None, db: AsyncSession) -> User:
    """
    Update the user's avatar URL.
    
    :param email: The email of the user to update.
    :type email: str
    :param url: The new avatar URL.
    :type url: str | None
    :param db: Asynchronous database session for executing queries.
    :type db: AsyncSession
    :return: The updated User object.
    :rtype: User
    """
    user = await get_user_by_email(email, db)
    user.avatar = url
    await db.commit()
    await db.refresh(user)
    return user
