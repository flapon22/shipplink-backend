from typing import Annotated
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer, HTTPBearer

from app.core.exceptions import InvalidToken
from app.utils import decode_access_token

oauth2_scheme_seller = OAuth2PasswordBearer(tokenUrl="/seller/token")
oauth2_scheme_partner = OAuth2PasswordBearer(tokenUrl="/partner/token")
# oauth2_scheme = "testing"

class AccessTokenBearer(HTTPBearer):
    async def __call__(self, request):
        token = await super().__call__(request)
        if not token:
            raise InvalidToken()
        

        return decode_access_token(token.credentials)


access_token_bearer = AccessTokenBearer()

Annotated[dict, Depends(access_token_bearer)]