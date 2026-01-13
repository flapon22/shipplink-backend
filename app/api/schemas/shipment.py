from datetime import datetime
from random import randint
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field
from app.database.models import ShipmentEvent, ShipmentStatus



def randon_destination():
    return randint(11000, 11999)

class BaseShipment(BaseModel):
    content: str = Field(
        description="Content of the shipment",
        min_length=2,
        max_length=30
    )
    weight: float = Field(
        description="Weight of the shipment in kilograms (kg)",
        lt=10,
        ge=1,
    )
    destination: int | None = Field(
        description="Destination zipcode, if not provided will be sent off to a random location",
        default_factory=randon_destination
    )


class TagRead(BaseModel):
    name: str
    instruction: str | None = Field(
        default=None,
        description="Instruction for the tag",
        max_length=200,
    )

class ShipmentRead(BaseShipment):
    id: UUID
    timeline: list[ShipmentEvent]    # seller: Seller
    # status: ShipmentStatus
    estimated_delivery: datetime
    tags: list[TagRead]

class Order(BaseModel):
    price: int
    title: str
    description: str


class ShipmentCreate(BaseShipment):
    client_contact_email: EmailStr
    client_contact_phone: str | None = Field(
        default=None,
        max_length=15,
        description="Phone number of the client"
    )

    # client_contact_email: str = Field(
    #     description="Email of the client",
    #     regex=r"^[\w\.-]+@[\w\.-]+\.\w+$"
    # )

class ShipmentUpdate(BaseModel):
    # content: str | None = Field(default=None)
    # weight: float | None = Field(default=None, le=25)
    # destination: int | None = Field(default=None)
    location: int | None = Field(default=None)
    status: ShipmentStatus | None = Field(default=None)
    verification_code: str | None = Field(
        default=None,
        description="Verification code sent to client via SMS"
    )
    description: str | None = Field(default=None)
    estimated_delivery: datetime | None = Field(default=None)

class ShipmentReview(BaseModel):
    rating: int = Field(
        ge=1,
        le=5,
        description="Rating from 1 to 5",
    )
    comment: str | None = Field(
        default=None,
        description="Comment about the shipment",
        max_length=500,
    )
    

