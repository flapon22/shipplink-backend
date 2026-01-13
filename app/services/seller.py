from sqlalchemy.ext.asyncio import AsyncSession
from app.api.schemas.seller import SellerCreateSchema
from app.database.models import Seller
# from passlib.context import CryptContext
from app.services.user import UserService


# pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class SellerService(UserService):
    def __init__(self, session: AsyncSession):
        super().__init__(Seller, session)

    async def add(self, seller_data: SellerCreateSchema, url: str) -> Seller:
        return await self._add_user(
            seller_data.model_dump(),
            url
        )
    

    async def add_many(self, sellers: list[dict]) -> None:
        try:
            await self._ensure_users(sellers)
        except Exception as e:
            print(f"[red]Error ensuring sellers: {e}[/red]")
            raise e
            


    async def token(self, email, password) -> str:
        # Validate the Credentials
        return await self._generate_token(email, password)
