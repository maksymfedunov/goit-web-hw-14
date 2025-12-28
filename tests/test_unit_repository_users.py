import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy.ext.asyncio import AsyncSession

from src.entity.models import User
from src.schemas.user import UserSchema
from src.repository.users import (
    get_user_by_email,
    create_user,
    update_token,
    confirmed_email,
    update_avatar_url,
)


class TestUsers(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.session = AsyncMock(spec=AsyncSession)

    async def test_get_user_by_email(self):
        user = User(id=1, email="test@example.com")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = user
        self.session.execute.return_value = mock_result
        result = await get_user_by_email(email="test@example.com", db=self.session)
        self.assertEqual(result, user)
        self.session.execute.assert_called_once()

    @patch("src.repository.users.Gravatar")
    async def test_create_user(self, mock_gravatar):
        gravatar_instance = mock_gravatar.return_value
        gravatar_instance.get_image.return_value = "https://avatar.url"

        body = UserSchema(
            email="test@example.com", username="johndoe", password="secret"
        )

        self.session.refresh.return_value = AsyncMock()
        result = await create_user(body=body, db=self.session)
        self.assertIsInstance(result, User)
        self.assertEqual(result.email, "test@example.com")
        self.assertEqual(result.username, "johndoe")
        self.assertEqual(result.avatar, "https://avatar.url")

        self.session.add.assert_called_once_with(result)
        self.session.commit.assert_awaited_once()
        self.session.refresh.assert_awaited_once_with(result)

    async def test_update_token(self):
        user = User(id=1, email="test@example.com", refresh_token=None)
        await update_token(user=user, token="new_refresh_token", db=self.session)
        self.assertEqual(user.refresh_token, "new_refresh_token")
        self.session.commit.assert_awaited_once()

    @patch("src.repository.users.get_user_by_email")
    async def test_confirmed_email(self, mock_get_user):
        user = User(id=1, email="test@example.com", confirmed=False)
        mock_get_user.return_value = user
        await confirmed_email(email="test@example.com", db=self.session)
        self.assertTrue(user.confirmed)
        self.session.commit.assert_awaited_once()
        mock_get_user.assert_awaited_once_with("test@example.com", self.session)

    @patch("src.repository.users.get_user_by_email")
    async def test_update_avatar_url(self, mock_get_user):
        user = User(id=1, email="test@example.com", avatar=None)
        mock_get_user.return_value = user
        self.session.refresh.return_value = AsyncMock()
        result = await update_avatar_url(
            email="test@example.com", url="https://new.avatar.url", db=self.session
        )
        self.assertEqual(result.avatar, "https://new.avatar.url")
        self.assertEqual(result, user)
        self.session.commit.assert_awaited_once()
        self.session.refresh.assert_awaited_once_with(user)
        mock_get_user.assert_awaited_once_with("test@example.com", self.session)
