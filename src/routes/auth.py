from fastapi import APIRouter, HTTPException, Depends, status, BackgroundTasks, Request
from fastapi.security import (
    OAuth2PasswordRequestForm,
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.email import send_email
from src.database.db import get_db
from src.repository import users as repositories_users
from src.schemas.user import RequestEmail, UserSchema, TokenSchema, UserResponse
from src.services.auth import auth_service
from src.conf import messages

router = APIRouter(prefix="/auth", tags=["auth"])
get_refresh_token = HTTPBearer()


@router.post(
    "/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def signup(
    body: UserSchema,
    bt: BackgroundTasks,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new user.

    :param body: User registration data
    :type body: UserSchema
    :param bt: Background task handler (for sending email)
    :type bt: BackgroundTasks
    :param request: HTTP request, used to get the base URL
    :type request: Request
    :param db: Asynchronous database session
    :type db: AsyncSession
    :return: Newly created user object
    :rtype: UserResponse
    :raises HTTPException: If a user with the given email already exists
    """
    exist_user = await repositories_users.get_user_by_email(body.email, db)
    if exist_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=messages.ACCOUNT_EXIST
        )
    body.password = auth_service.get_password_hash(body.password)
    new_user = await repositories_users.create_user(body, db)
    bt.add_task(send_email, new_user.email, new_user.username, str(request.base_url))
    return new_user


@router.post("/login", response_model=TokenSchema)
async def login(
    body: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)
):
    """
    Authenticate a user and return access and refresh tokens.

    :param body: Login form data containing username (email) and password
    :type body: OAuth2PasswordRequestForm
    :param db: Asynchronous database session
    :type db: AsyncSession
    :return: Dictionary containing access token, refresh token, and token type
    :rtype: dict
    :raises HTTPException: If the email does not exist, is not confirmed, or the password is invalid
    """
    user = await repositories_users.get_user_by_email(body.username, db)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=messages.INVALID_EMAIL
        )
    if not user.confirmed:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=messages.EMAIL_NOT_CONFIRMED
        )
    if not auth_service.verify_password(body.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=messages.INVALID_PASSWORD
        )
    
    access_token = await auth_service.create_access_token(data={"sub": user.email})
    refresh_token = await auth_service.create_refresh_token(data={"sub": user.email})
    await repositories_users.update_token(user, refresh_token, db)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.get("/refresh_token", response_model=TokenSchema)
async def refresh_token(
    credentials: HTTPAuthorizationCredentials = Depends(get_refresh_token),
    db: AsyncSession = Depends(get_db),
):
    """
    Refresh access and refresh tokens using a valid refresh token.
    
    :param credentials: HTTP authorization credentials containing the refresh token
    :type credentials: HTTPAuthorizationCredentials
    :param db: Asynchronous database session
    :type db: AsyncSession
    :return: Dictionary containing new access token, refresh token, and token type
    :rtype: dict
    :raises HTTPException: If the refresh token is invalid
    """
    token = credentials.credentials
    email = await auth_service.decode_refresh_token(token)
    user = await repositories_users.get_user_by_email(email, db)
    if user.refresh_token != token:
        await repositories_users.update_token(user, None, db)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=messages.INVALID_REFRESH_TOKEN
        )

    access_token = await auth_service.create_access_token(data={"sub": email})
    refresh_token = await auth_service.create_refresh_token(data={"sub": email})
    await repositories_users.update_token(user, refresh_token, db)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.get("/confirmed_email/{token}")
async def confirmed_email(token: str, db: AsyncSession = Depends(get_db)):
    """
    Confirm a user's email address using a verification token.

    :param token: Email verification token
    :type token: str
    :param db: Asynchronous database session
    :type db: AsyncSession
    :return: Confirmation message
    :rtype: dict
    """
    email = await auth_service.get_email_from_token(token)
    user = await repositories_users.get_user_by_email(email, db)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=messages.VERIFICATION_ERROR
        )
    if user.confirmed:
        return {"message": "Your email is already confirmed"}
    await repositories_users.confirmed_email(email, db)
    return {"message": "Email confirmed"}


@router.post("/request_email")
async def request_email(
    body: RequestEmail,
    background_tasks: BackgroundTasks,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Resend email confirmation link to the user.
    
    :param body: RequestEmail object containing the user's email
    :type body: RequestEmail
    :param background_tasks: Background task handler (for sending email)
    :type background_tasks: BackgroundTasks
    :param request: HTTP request, used to get the base URL
    :type request: Request
    :param db: Asynchronous database session
    :type db: AsyncSession
    :return: Message indicating the email has been sent
    :rtype: dict
    """
    user = await repositories_users.get_user_by_email(body.email, db)

    if user.confirmed:
        return {"message": "Your email is already confirmed"}
    if user:
        background_tasks.add_task(
            send_email, user.email, user.username, str(request.base_url)
        )
    return {"message": "Check your email for confirmation."}
