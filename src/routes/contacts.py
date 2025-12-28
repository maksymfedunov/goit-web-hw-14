from fastapi import APIRouter, HTTPException, Depends, status, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_limiter.depends import RateLimiter

from src.entity.models import User
from src.database.db import get_db
from src.repository import contacts as repositories_contacts
from src.schemas.contact import ContactSchema, ContactUpdateSchema, ContactResponse
from src.services.auth import auth_service

router = APIRouter(prefix="/contacts", tags=["contacts"])


@router.get(
    "/",
    response_model=list[ContactResponse],
    dependencies=[Depends(lambda: RateLimiter(times=5, seconds=60))],
)
async def get_contacts(
    limit: int = Query(10, ge=10, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(auth_service.get_current_user),
):
    """
    Retrieve a list of contacts.

    :param limit: Maximum number of contacts to retrieve
    :type limit: int
    :param offset: Number of contacts to skip before retrieving
    :type offset: int
    :param db: Asynchronous database session
    :type db: AsyncSession
    :param user: Current authenticated user
    :type user: User
    :return: List of contact objects
    :rtype: list[ContactResponse]
    """
    contacts = await repositories_contacts.get_contacts(limit, offset, db)
    return contacts


@router.get(
    "/birthdays/next_week",
    response_model=list[ContactResponse],
    dependencies=[Depends(lambda: RateLimiter(times=5, seconds=60))],
)
async def birthdays_next_week(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(auth_service.get_current_user),
):
    """
    Retrieve contacts with birthdays in the next week.
    :param db: Asynchronous database session
    :type db: AsyncSession
    :param user: Current authenticated user
    :type user: User
    :return: List of contact objects with birthdays in the next week
    :rtype: list[ContactResponse]
    """
    contacts = await repositories_contacts.get_birthdays_next_week(db)
    return contacts


@router.get(
    "/search",
    response_model=list[ContactResponse],
    dependencies=[Depends(lambda: RateLimiter(times=5, seconds=60))],
)
async def search_contacts(
    q: str = Query(..., description="Пошук за ім’ям, прізвищем або email"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(auth_service.get_current_user),
):
    """
    Search contacts by name, surname, or email.
    
    :param q: Search query string
    :type q: str
    :param db: Asynchronous database session
    :type db: AsyncSession
    :param user: Current authenticated user
    :type user: User
    :return: List of contact objects matching the search query
    :rtype: list[ContactResponse]
    """
    contacts = await repositories_contacts.search_contacts(q, db)
    return contacts


@router.get(
    "/{contact_id}",
    response_model=ContactResponse,
    dependencies=[Depends(lambda: RateLimiter(times=5, seconds=60))],
)
async def get_contact(
    contact_id: int = Path(ge=1),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(auth_service.get_current_user),
):
    """
    Retrieve a specific contact by ID.
    
    :param contact_id: ID of the contact to retrieve
    :type contact_id: int
    :param db: Asynchronous database session
    :type db: AsyncSession
    :param user: Current authenticated user
    :type user: User
    :return: Contact object
    :rtype: ContactResponse
    """
    contact = await repositories_contacts.get_contact(contact_id, db)
    if contact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="NOT FOUND")
    return contact


@router.post(
    "/",
    response_model=ContactResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(lambda: RateLimiter(times=2, seconds=60))],
)
async def create_contact(
    body: ContactSchema,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(auth_service.get_current_user),
):
    """
    Create a new contact.
    
    :param body: Contact data
    :type body: ContactSchema
    :param db: Asynchronous database session
    :type db: AsyncSession
    :param user: Current authenticated user
    :type user: User
    :return: Created contact object
    :rtype: ContactResponse
    """
    contact = await repositories_contacts.create_contact(body, db)
    return contact


@router.put(
    "/{contact_id}", dependencies=[Depends(lambda: RateLimiter(times=5, seconds=60))]
)
async def update_contact(
    body: ContactUpdateSchema,
    contact_id: int = Path(ge=1),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(auth_service.get_current_user),
):
    """
    Update an existing contact.
    
    :param body: Updated contact data
    :type body: ContactUpdateSchema
    :param contact_id: ID of the contact to update
    :type contact_id: int
    :param db: Asynchronous database session
    :type db: AsyncSession
    :param user: Current authenticated user
    :type user: User
    :return: Updated contact object
    :rtype: ContactResponse
    """
    contact = await repositories_contacts.update_contact(contact_id, body, db)
    if contact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="NOT FOUND")
    return contact


@router.delete(
    "/{contact_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(lambda: RateLimiter(times=5, seconds=60))],
)
async def delete_contact(
    contact_id: int = Path(ge=1),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(auth_service.get_current_user),
):
    """
    Delete a contact by ID.
    
    :param contact_id: ID of the contact to delete
    :type contact_id: int
    :param db: Asynchronous database session
    :type db: AsyncSession
    :param user: Current authenticated user
    :type user: User
    :return: Deleted contact object
    :rtype: ContactResponse
    """
    contact = await repositories_contacts.delete_contact(contact_id, db)
    return contact
