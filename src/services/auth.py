from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, status
from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError, jwt

from src.database.db import get_db
from src.repository import users as repository_users
from src.conf.config import config


class Auth:
    """
    Authentication service for handling password hashing, JWT token creation and validation,
    and retrieving the current user from a token.

    Attributes:
        pwd_context (CryptContext): Password hashing context using Argon2.
        SECRET_KEY (str): Secret key for JWT encoding/decoding.
        ALGORITHM (str): JWT algorithm used for encoding.
        now (datetime): Current UTC datetime.
        oauth2_scheme (OAuth2PasswordBearer): FastAPI OAuth2 password bearer.
    """
    
    pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
    SECRET_KEY = config.SECRET_KEY_JWT
    ALGORITHM = config.ALGORITHM
    now = datetime.now(timezone.utc)

    def verify_password(self, plain_password, hashed_password):
        """
        Verify that the provided plain password matches the hashed password.

        :param plain_password: The plaintext password to verify
        :type plain_password: str
        :param hashed_password: The hashed password to compare against
        :type hashed_password: str
        :return: True if passwords match, False otherwise
        :rtype: bool
        """
        return self.pwd_context.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str):
        """
        Hash a plaintext password.

        :param password: Plaintext password
        :type password: str
        :return: Hashed password
        :rtype: str
        """
        return self.pwd_context.hash(password)

    oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")

    async def create_access_token(
        self, data: dict, expires_delta: Optional[float] = None
    ):
        """
        Create a JWT access token with optional expiration.

        :param data: Data to include in the token payload
        :type data: dict
        :param expires_delta: Token expiration time in seconds (default 15 minutes)
        :type expires_delta: Optional[float]
        :return: Encoded JWT access token
        :rtype: str
        """
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now(timezone.utc) + timedelta(seconds=expires_delta)
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=15)
        to_encode.update(
            {"iat": datetime.now(timezone.utc), "exp": expire, "scope": "access_token"}
        )
        encoded_access_token = jwt.encode(
            to_encode, self.SECRET_KEY, algorithm=self.ALGORITHM
        )
        return encoded_access_token

    async def create_refresh_token(
        self, data: dict, expires_delta: Optional[float] = None
    ):
        """
        Create a JWT refresh token with optional expiration.

        :param data: Data to include in the token payload
        :type data: dict
        :param expires_delta: Token expiration time in seconds (default 7 days)
        :type expires_delta: Optional[float]
        :return: Encoded JWT refresh token
        :rtype: str
        """
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now(timezone.utc) + timedelta(seconds=expires_delta)
        else:
            expire = datetime.now(timezone.utc) + timedelta(days=7)
        to_encode.update(
            {"iat": datetime.now(timezone.utc), "exp": expire, "scope": "refresh_token"}
        )
        encoded_refresh_token = jwt.encode(
            to_encode, self.SECRET_KEY, algorithm=self.ALGORITHM
        )
        return encoded_refresh_token

    async def decode_refresh_token(self, refresh_token: str):
        """
        Decode and validate a refresh token, returning the user's email if valid.

        :param refresh_token: JWT refresh token
        :type refresh_token: str
        :return: Email contained in the token
        :rtype: str
        :raises HTTPException: If the token is invalid or scope is incorrect
        """
        try:
            payload = jwt.decode(
                refresh_token, self.SECRET_KEY, algorithms=[self.ALGORITHM]
            )
            if payload["scope"] == "refresh_token":
                email = payload["sub"]
                return email
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid scope for token",
            )
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
            )

    async def get_current_user(
        self, token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)
    ):
        """
        Retrieve the current user from an access token.

        :param token: JWT access token provided in Authorization header
        :type token: str
        :param db: Asynchronous database session
        :type db: AsyncSession
        :return: User object corresponding to the token
        :rtype: User
        :raises HTTPException: If token is invalid, expired, or user does not exist
        """
        credentials_exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

        try:
            payload = jwt.decode(token, self.SECRET_KEY, algorithms=[self.ALGORITHM])
            if payload["scope"] == "access_token":
                email = payload["sub"]
                if email is None:
                    raise credentials_exception
            else:
                raise credentials_exception
        except JWTError as e:
            raise credentials_exception

        user = await repository_users.get_user_by_email(email, db)
        if user is None:
            raise credentials_exception
        return user

    def create_email_token(self, data: dict):
        """
        Create a JWT token for email verification.

        :param data: Data to include in the token payload
        :type data: dict
        :return: Encoded JWT token for email verification
        :rtype: str
        """
        to_encode = data.copy()
        expire = datetime.now(timezone.utc) + timedelta(days=1)
        to_encode.update({"iat": datetime.now(timezone.utc), "exp": expire})
        token = jwt.encode(to_encode, self.SECRET_KEY, algorithm=self.ALGORITHM)
        return token

    async def get_email_from_token(self, token: str):
        """
        Decode an email verification token and return the email.

        :param token: JWT token for email verification
        :type token: str
        :return: Email extracted from token
        :rtype: str
        :raises HTTPException: If the token is invalid
        """
        try:
            payload = jwt.decode(token, self.SECRET_KEY, algorithms=[self.ALGORITHM])
            email = payload["sub"]
            return email
        except JWTError as e:
            print(e)
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid token for email verification",
            )


auth_service = Auth()
