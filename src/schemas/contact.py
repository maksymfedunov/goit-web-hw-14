from datetime import date
from pydantic import BaseModel, EmailStr, Field
from typing import Optional


class ContactSchema(BaseModel):
    first_name: str = Field(min_length=3, max_length=50)
    last_name: str = Field(min_length=3, max_length=50)
    email: EmailStr = Field(max_length=100)
    phone: str = Field(min_length=9, max_length=15)
    birthday: date
    additional_data: Optional[str] = None


class ContactUpdateSchema(ContactSchema):
    additional_data: str


class ContactResponse(BaseModel):
    id: int = 1
    first_name: str
    last_name: str
    email: EmailStr
    phone: str
    birthday: date
    additional_data: str

    model_config = {
        "from_attributes": True
    }