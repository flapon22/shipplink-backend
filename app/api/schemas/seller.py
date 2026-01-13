from pydantic import BaseModel, EmailStr, Field

class BaseSellerSchema(BaseModel):
    name: str = Field(
        description="Name of the seller",
        min_length=2,
        max_length=50
    )
    email: EmailStr = Field(
        description="Email address of the seller"
    )
    zip_code: int | None = Field(
        description="Zip code of the seller's address",
        default=None
    )

class SellerResponseSchema(BaseSellerSchema):
    pass


class SellerCreateSchema(BaseSellerSchema):
    password: str = Field(
        description="Password for the seller account",
        min_length=4
    )