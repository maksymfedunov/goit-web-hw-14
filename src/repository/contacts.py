from datetime import date, timedelta
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.entity.models import Contact
from src.schemas.contact import ContactSchema, ContactUpdateSchema


async def get_contacts(limit: int, offset: int, db: AsyncSession):
    """
    Retrieve a list of contacts with pagination.

    :param limit: Maximum number of contacts to retrieve.
    :type limit: int
    :param offset: Number of contacts to skip before starting to collect the result set.
    :type offset: int
    :param db: Asynchronous database session for executing queries.
    :type db: AsyncSession
    :return: List of Contact objects.
    :rtype: list[Contact]
    """
    stmt = select(Contact).offset(offset).limit(limit)
    contacts = await db.execute(stmt)
    return contacts.scalars().all()


async def get_contact(contact_id: int, db: AsyncSession):
    """
    Retrieve a single contact by its ID.
    
    :param contact_id: The ID of the contact to retrieve.
    :type contact_id: int
    :param db: Asynchronous database session for executing queries.
    :type db: AsyncSession
    :return: Contact object if found, else None.
    :rtype: Contact | None
    """
    stmt = select(Contact).filter_by(id=contact_id)
    contact = await db.execute(stmt)
    return contact.scalar_one_or_none()


async def create_contact(body: ContactSchema, db: AsyncSession):
    """
    Create a new contact.

    :param body: Data for creating a new contact.
    :type body: ContactSchema
    :param db: Asynchronous database session for executing queries.
    :type db: AsyncSession
    :return: The created Contact object.
    :rtype: Contact
    """
    contact = Contact(**body.model_dump(exclude_unset=True))
    db.add(contact)
    await db.commit()
    await db.refresh(contact)
    return contact


async def update_contact(contact_id: int, body: ContactUpdateSchema, db: AsyncSession):
    """
    Update an existing contact.

    :param contact_id: The ID of the contact to update.
    :type contact_id: int
    :param body: Data for updating the contact.
    :type body: ContactUpdateSchema
    :param db: Asynchronous database session for executing queries.
    :type db: AsyncSession
    :return: The updated Contact object if found, else None.
    :rtype: Contact | None
    """
    stmt = select(Contact).filter_by(id=contact_id)
    result = await db.execute(stmt)
    contact = result.scalar_one_or_none()
    if contact:
        contact.first_name = body.first_name
        contact.last_name = body.last_name
        contact.email = body.email
        contact.phone = body.phone
        contact.birthday = body.birthday
        contact.additional_data = body.additional_data
        await db.commit()
        await db.refresh(contact)
    return contact


async def delete_contact(contact_id: int, db: AsyncSession):
    """
    Delete a contact by its ID.
    
    :param contact_id: The ID of the contact to delete.
    :type contact_id: int
    :param db: Asynchronous database session for executing queries.
    :type db: AsyncSession
    :return: The deleted Contact object if found, else None.
    :rtype: Contact | None
    """
    stmt = select(Contact).filter_by(id=contact_id)
    contact = await db.execute(stmt)
    contact = contact.scalar_one_or_none()
    if contact:
        await db.delete(contact)
        await db.commit()
    return contact


async def search_contacts(query: str, db: AsyncSession):
    """
    Search for contacts by first name, last name, or email.
    
    :param query: The search query string.
    :type query: str
    :param db: Asynchronous database session for executing queries.
    :type db: AsyncSession
    :return: List of Contact objects matching the search criteria.
    :rtype: list[Contact]
    """
    stmt = select(Contact).where(
        or_(
            Contact.first_name.ilike(f"{query}"),
            Contact.last_name.ilike(f"{query}"),
            Contact.email.ilike(f"{query}"),
        )
    )
    result = await db.execute(stmt)
    return result.scalars().all()


async def get_birthdays_next_week(db):
    """
    Get contacts with birthdays in the next week.
    
    :param db: Asynchronous database session for executing queries.
    :type db: AsyncSession
    :return: List of Contact objects with upcoming birthdays.
    :rtype: list[Contact]
    """
    
    today = date.today()
    in_seven_days = today + timedelta(days=7)

    stmt = select(Contact)
    result = await db.execute(stmt)
    contacts = result.scalars().all()

    upcoming = []
    for c in contacts:
        if c.birthday:
            birthday_this_year = c.birthday.replace(year=today.year)
            if today <= birthday_this_year <= in_seven_days:
                upcoming.append(c)
    return upcoming
