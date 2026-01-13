from pydantic import BaseModel, EmailStr, Field

class BaseDeliveryPartnerSchema(BaseModel):
    name: str = Field(
        description="Name of the DeliveryPartner",
        min_length=2,
        max_length=50
    )
    email: EmailStr = Field(
        description="Email address of the DeliveryPartner"
    )
    max_handling_capacity: int

class DeliveryPartnerResponseSchema(BaseDeliveryPartnerSchema):
    pass


class DeliveryPartnerUpdateSchema(BaseModel):
    serviceable_zip_codes: list[int] | None = Field(default=None, description="List of serviceable zip codes")
    max_handling_capacity: int | None = Field(default=None, description="Maximum handling capacity of the DeliveryPartner")


class DeliveryPartnerCreateSchema(BaseDeliveryPartnerSchema):
    serviceable_zip_codes: list[int]
    password: str = Field(
        description="Password for the DeliveryPartner account",
        min_length=4
    )