from datetime import timedelta
from typing import Generic, Type, TypeVar
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from passlib.context import CryptContext

from app.core.exceptions import BadCredentials, ClientNotVerified, EntityNotFound, InvalidToken
from app.database.models import User  # Ensure this is the SQLAlchemy/SQLModel User model with an 'email' column
from app.services.base import BaseService
from app.utils import decode_url_safe_token, generate_access_token, generate_url_safe_token, hash_password, verify_password
from app.worker.tasks import send_html_email



# pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
UserType = TypeVar("UserType", bound=User)



class UserService(BaseService, Generic[UserType]):
    def __init__(self, type: Type[UserType], session: AsyncSession):
        super() .__init__(type, session)

        self.session = session
        self.modelClass = type
        # self.notification_service = NotificationService(tasks)

    async def _add_user(self, data: dict, url: str) -> UserType:
        user = self.modelClass(
            **data,
            password_hash = hash_password(data["password"]),
        )

        user = await self._add(user)

        token = generate_url_safe_token({
            "email": user.email,
            "id": str(getattr(user, "id", None)),
        })

        build_url = f"{url}?token={token}"

        send_html_email.delay(
            recipients=[user.email],
            subject="Verify Your Account With Us",
            context={
                "username": user.name,
                "verification_url": build_url,
            },
            template_name="email_verify.html",
        )

        return user
    
    
    async def _ensure_users(self, users: list[dict]) -> list[UserType]:

        emails = [u["email"] for u in users]

        stmt = select(self.modelClass).where(getattr(self.modelClass, "email").in_(emails))
        res = await self.session.execute(stmt)
        existing_emails = set(res.scalars().all())

        new_users = [
            self.modelClass(**u) for u in users
            if u["email"] not in existing_emails
        ]

        self.session.add_all(new_users)
        await self.session.flush(new_users)
        await self.session.commit()
        return new_users
    

    async def verify_email(self, token: str):
        token_data = decode_url_safe_token(token)

        if not token_data:
            raise InvalidToken()
        
        user = await self._get(UUID(token_data["id"]))
        
        user.email_verified = True
        await self._update(user)


    async def _get_by_email(self, email: str) -> UserType:
        result = await self.session.scalars(
            select(self.modelClass).where(getattr(self.modelClass, "email") == email)
        )

        usr = result.one_or_none()

        if not usr:
            raise EntityNotFound()
        
        return usr
    
    
    async def _generate_token(self, email, password) -> str:
        # Validate the Credentials
        
        user = await self._get_by_email(email)

        if not user or not verify_password(password, user.password_hash):
            raise BadCredentials()
        
        if not user.email_verified:
            raise ClientNotVerified()

                
        return generate_access_token(data={
            "user": {
                "name": user.name, 
                "id": str(getattr(user, "id")), # Changed from user.id to user.email, or replace with the correct unique identifier
            }
        })
    

    async def send_password_reset_email(self, email: str, url: str):
        user = await self._get_by_email(email)
        
        token = generate_url_safe_token(
            {"id": str(getattr(user, "id", None))},
            salt="password_reset",
        )

        build_url = f"{url}?token={token}"

        send_html_email.delay(
            recipients=[user.email],
            subject="Reset Your Password",
            context={
                "username": user.name,
                "reset_url": build_url,
            },
            template_name="email_reset_password.html",
        )

    
    async def reset_password(self, token: str, new_password: str) -> bool:
        token_data = decode_url_safe_token(
            token,
            salt="password_reset",
            expiry=timedelta(days=1),
        )

        if not token_data:
            return False
        
        user = await self._get(UUID(token_data["id"]))
        
        user.password_hash = hash_password(new_password)
        await self._update(user)

        return True
