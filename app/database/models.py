from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4

from pydantic import EmailStr
from sqlalchemy import select
from sqlmodel import Relationship, SQLModel, Field, Column
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects import postgresql
from app.core.exceptions import EntityNotFound


class TagName(str, Enum):
    EXPRESS = "express"
    STANDARD = "standard"
    FRAGILE = "fragile"
    HEAVY = "heavy"
    INTERNATIONAL = "international"
    DOMESTIC = "domestic"
    PERISHABLE = "perishable"
    RETURN = "return"
    DOCUMENTS = "documents"
    ELECTRONICS = "electronics"

    async def tag(self, session: AsyncSession) -> "Tag":
        statement = select(Tag).where(getattr(Tag, "name") == self.value)
        result = await session.execute(statement)
        tag = result.scalars().first()


        if not tag:
            raise EntityNotFound()
        
        return tag

class ShipmentStatus(str, Enum):
    placed = "placed"
    in_transit = "in_transit"
    out_for_delivery = "out_for_delivery"
    delivered = "delivered"
    cancelled= "cancelled"


class ServiceableLocation(SQLModel, table=True):
    __tablename__ = "serviceable_location"

    partner_id: UUID = Field(foreign_key="delivery_partner.id", primary_key=True)
    location_id: int = Field(foreign_key="location.zip_code", primary_key=True)


class ShipmentTag(SQLModel, table=True):
    __tablename__ = "shipment_tag"

    shipment_id: UUID = Field(foreign_key="shipment.id", primary_key=True)

    tag_id: UUID = Field(foreign_key="tag.id", primary_key=True)


    # shipment: "Shipment" = Relationship(
    #     back_populates="tags",
    #     sa_relationship_kwargs={"lazy": "selectin"},
    # )

    # tag: Tag = Relationship(
    #     back_populates="shipments",
    #     sa_relationship_kwargs={"lazy": "selectin"},
    # )


class Tag(SQLModel, table=True):
    __tablename__ = "tag"

    id: UUID = Field(
        sa_column=Column(
            postgresql.UUID,
            default=uuid4,
            primary_key=True,
        )
    )

    name: TagName
    instruction: str | None = Field(default=None, max_length=200)

    shipments: list["Shipment"] = Relationship(
        back_populates="tags",
        link_model=ShipmentTag,
        sa_relationship_kwargs={"lazy": "immediate"},

    )


class Shipment(SQLModel, table=True):
    __tablename__ = "shipment"

    id: UUID = Field(
        sa_column=Column(
            postgresql.UUID,
            default=uuid4,
            primary_key=True,
        )
    )
    content: str
    weight: float = Field(le=25)
    destination: int
    # status: ShipmentStatus = Field(default=ShipmentStatus.placed)
    estimated_delivery: datetime

    timeline: list["ShipmentEvent"] = Relationship(
        back_populates="shipment",
        sa_relationship_kwargs={"lazy": "selectin"},
    )

    seller_id: UUID = Field(foreign_key="seller.id")
    seller: "Seller" = Relationship(
        back_populates="shipments",
        sa_relationship_kwargs={"lazy": "selectin"},
    )

    delivery_partner_id: UUID = Field(foreign_key="delivery_partner.id")
    
    delivery_partner: "DeliveryPartner" = Relationship(
        back_populates="shipments",
        sa_relationship_kwargs={"lazy": "selectin"},
    )

    review: "Review" = Relationship(
        back_populates="shipment",
        sa_relationship_kwargs={"lazy": "selectin"},
    )

    client_contact_email: EmailStr
    client_contact_phone: str | None = Field(max_length=15, default=None)

    tags: list["Tag"] = Relationship(
        back_populates="shipments",
        link_model=ShipmentTag,
        sa_relationship_kwargs={"lazy": "immediate"},

    )

    created_at: datetime = Field(
        sa_column=Column(
            postgresql.TIMESTAMP(timezone=True),
            default=datetime.now,

        ),
    ) 
    @property
    def status(self) -> ShipmentStatus | None:
        return self.timeline[-1].status if len(self.timeline) > 0 else None
    

class ShipmentEvent(SQLModel, table=True):
    __tablename__ = "shipment_event"

    id: UUID = Field(
        sa_column=Column(
            postgresql.UUID,
            default=uuid4,
            primary_key=True,
        )
    )

    location: int
    status: ShipmentStatus
    description: str | None = Field(default=None)

    shipment_id: UUID = Field(foreign_key="shipment.id")
    shipment: Shipment = Relationship(
        back_populates="timeline",
        sa_relationship_kwargs={"lazy": "selectin"},
    )

    created_at: datetime = Field(
        sa_column=Column(
            postgresql.TIMESTAMP(timezone=True),
            default=datetime.now,

        ),
    ) 


class User(SQLModel):
    name: str
    email: EmailStr = Field(unique=True)
    email_verified: bool = Field(default=False)
    password_hash: str = Field(exclude=True)


class Location(SQLModel, table=True):
    __tablename__ = "location"

    zip_code: int = Field(primary_key=True)

    delivery_partners: list["DeliveryPartner"] = Relationship(
        back_populates="serviceable_locations",
        link_model=ServiceableLocation,
        sa_relationship_kwargs={"lazy": "selectin"},
    )


class Seller(User, table=True):
    __tablename__ = "seller"

    id: UUID = Field(
        sa_column=Column(
            postgresql.UUID,
            default=uuid4,
            primary_key=True,
        )
    )

    shipments: list[Shipment] = Relationship(
        back_populates="seller",
        sa_relationship_kwargs={"lazy": "selectin"},
    )

    address: str | None = Field(default=None)
    zip_code: int | None = Field(default=None)  

    created_at: datetime = Field(
        sa_column=Column(
            postgresql.TIMESTAMP(timezone=True),
            default=datetime.now,

        ),
    )
    

class DeliveryPartner(User, table=True):
    __tablename__ = "delivery_partner"
    id: UUID = Field(
        sa_column=Column(
            postgresql.UUID,
            default=uuid4,
            primary_key=True,
        )
    )

    # serviceable_zip_codes: list[int] = Field(
    #     sa_column=Column(ARRAY(INTEGER)),
    # )

    serviceable_locations: list[Location] = Relationship(
        back_populates="delivery_partners",
        link_model=ServiceableLocation,
        sa_relationship_kwargs={"lazy": "selectin"},
    )

    max_handling_capacity: int

    shipments: list[Shipment] = Relationship(
        back_populates="delivery_partner",
        sa_relationship_kwargs={"lazy": "selectin"},
    )

    created_at: datetime = Field(
        sa_column=Column(
            postgresql.TIMESTAMP(timezone=True),
            default=datetime.now,

        ),
    ) 

    @property
    def active_shipments(self):
        return [
            shipment
            for shipment in self.shipments
            if shipment.status != ShipmentStatus.delivered
            or shipment.status != ShipmentStatus.cancelled
        ]
    
    @property
    def current_handling_capacity(self):
        return self.max_handling_capacity - len(self.active_shipments)


class Review(SQLModel, table=True):
    __tablename__ = "review"

    id: UUID = Field(
        sa_column=Column(
            postgresql.UUID,
            default=uuid4,
            primary_key=True,
        )
    )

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

    shipment_id: UUID = Field(foreign_key="shipment.id")
    shipment: Shipment = Relationship(
        back_populates="review",
        sa_relationship_kwargs={"lazy": "selectin"},
    )

    created_at: datetime = Field(
        sa_column=Column(
            postgresql.TIMESTAMP(timezone=True),
            default=datetime.now,
        ),
    ) 