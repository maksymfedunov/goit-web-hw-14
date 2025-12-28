from datetime import date, timedelta
import unittest
from unittest.mock import AsyncMock, MagicMock

from sqlalchemy.ext.asyncio import AsyncSession

from src.entity.models import Contact, User
from src.schemas.contact import ContactSchema, ContactUpdateSchema
from src.repository.contacts import (
    get_birthdays_next_week,
    get_contact,
    get_contacts,
    create_contact,
    search_contacts,
    update_contact,
    delete_contact,
)


class TestContacts(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.session = AsyncMock(spec=AsyncSession)
        self.user = User(id=1)

    async def test_get_contacts(self):
        contacts = [Contact(), Contact(), Contact()]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = contacts
        self.session.execute.return_value = mock_result
        result = await get_contacts(limit=10, offset=0, db=self.session)
        self.assertEqual(result, contacts)

    async def test_get_contact(self):
        contact = Contact(id=1)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = contact
        self.session.execute.return_value = mock_result
        result = await get_contact(contact_id=1, db=self.session)
        self.assertEqual(result, contact)

    async def test_create_contact(self):
        body = ContactSchema(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="1234567890",
            birthday="2000-01-01",
        )
        result = await create_contact(body, self.session)
        self.assertIsInstance(result, Contact)
        self.assertEqual(result.first_name, body.first_name)
        self.assertEqual(result.last_name, body.last_name)
        self.assertEqual(result.email, body.email)
        self.assertEqual(result.phone, body.phone)
        self.assertEqual(result.birthday, body.birthday)

    async def test_update_contact(self):
        contact = Contact(
            id=1,
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="1234567890",
            birthday="2000-01-01",
            additional_data="",
        )

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = contact
        self.session.execute.return_value = mock_result
        self.session.refresh.return_value = AsyncMock()

        body = ContactUpdateSchema(
            first_name="Jane",
            last_name="Smith",
            email="jane@example.com",
            phone="0987654321",
            birthday="1990-02-02",
            additional_data="note: updated",
        )

        result = await update_contact(contact_id=1, body=body, db=self.session)
        self.assertIsInstance(result, Contact)
        self.assertEqual(result.first_name, "Jane")
        self.assertEqual(result.last_name, "Smith")
        self.assertEqual(result.email, "jane@example.com")
        self.assertEqual(result.phone, "0987654321")
        self.assertEqual(str(result.birthday), "1990-02-02")
        self.assertEqual(result.additional_data, "note: updated")

    async def test_delete_contact(self):
        mocked_contact = MagicMock()
        mocked_contact.scalar_one_or_none.return_value = Contact(
            id=1,
            first_name="test_first_name",
            last_name="test_last_name",
            email="test@example.com",
            phone="1234567890",
            birthday="2000-01-01",
            additional_data="note: updated",
            user=self.user,
        )
        self.session.execute.return_value = mocked_contact
        result = await delete_contact(1, self.session)
        self.session.delete.assert_called_once()
        self.session.commit.assert_called_once()
        self.assertIsInstance(result, Contact)

    async def test_search_contacts(self):
        contacts = [
            Contact(id=1, first_name="John", last_name="Doe", email="john@example.com"),
            Contact(id=2, first_name="Jane", last_name="Smith", email="jane@example.com"),
        ]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = contacts
        self.session.execute.return_value = mock_result
        query = "John"
        result = await search_contacts(query=query, db=self.session)
        self.assertEqual(result, contacts)

    async def test_get_birthdays_next_week(self):
        today = date.today()
        in_range = today + timedelta(days=3)
        out_of_range = today + timedelta(days=10)
        contacts = [
            Contact(id=1, first_name="John", birthday=in_range),
            Contact(id=2, first_name="Jane", birthday=out_of_range),
            Contact(id=3, first_name="Doe", birthday=None),
        ]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = contacts
        self.session.execute.return_value = mock_result
        result = await get_birthdays_next_week(db=self.session)
        self.assertEqual(result, [contacts[0]])
        self.session.execute.assert_called_once()


if __name__ == "__main__":
    unittest.main()
