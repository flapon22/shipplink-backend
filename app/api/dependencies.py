from typing import Annotated
from uuid import UUID

from fastapi import Depends
from app.core.exceptions import ClientNotAuthorized, InvalidToken
from app.core.security import oauth2_scheme_seller, oauth2_scheme_partner
from app.database.models import DeliveryPartner, Seller
from app.database.redis import is_jti_blacklisted
from app.services.partner import DeliveryPartnerService
from app.services.seller import SellerService
from app.services.shipment import ShipmentService
from app.database.session import SessionDep
from app.services.shipment_event import ShipmentEventService
from app.utils import decode_access_token


# SessionDep = Annotated[AsyncSession, Depends(get_session)]


# Access token data dep
async def _get_access_token(token: str) -> dict:
    decoded_token = decode_access_token(token)

    if not decoded_token or await is_jti_blacklisted(decoded_token["jti"]):
        raise InvalidToken()

    return decoded_token

## Seller Access Token data
async def get_seller_access_token(token: Annotated[str, Depends(oauth2_scheme_seller)]) -> dict:
    return await _get_access_token(token)


## Seller Access Token data
async def get_partner_access_token(token: Annotated[str, Depends(oauth2_scheme_partner)]) -> dict:
    return await _get_access_token(token)


## Logged in Seller
async def get_current_seller(
    token_data: Annotated[dict, Depends(get_seller_access_token)],
    session: SessionDep,
):
    seller = await session.get(Seller, UUID(token_data["user"]["id"]))
    if not seller:
        raise ClientNotAuthorized()
    
    return seller


## Logged in partner
async def get_current_partner(
    token_data: Annotated[dict, Depends(get_partner_access_token)],
    session: SessionDep,
):
    partner = await session.get(DeliveryPartner, UUID(token_data["user"]["id"]))
    if not partner:
        raise ClientNotAuthorized()
    
    return partner



def get_shipment_service( session: SessionDep) -> ShipmentService:
    return ShipmentService(
        session,
        DeliveryPartnerService(session),
        ShipmentEventService(session),
    )


def get_seller_service(session: SessionDep) -> SellerService:
    
    return SellerService(session)

#Delivery partner service dep
def get_delivery_partner_service(session: SessionDep) -> DeliveryPartnerService:
    return DeliveryPartnerService(session)


# ServiceDep = Annotated[ShipmentService, Depends(get_shipment_service)]

## Logged In Seller dep Annotation
LoggedSellerDep = Annotated[Seller, Depends(get_current_seller)]

## Logged In Partner dep Annotation
LoggedPartnerDep = Annotated[DeliveryPartner, Depends(get_current_partner)]

## Delivery partner service dep annotation
DeliveryPartnerServiceDep = Annotated[DeliveryPartnerService, Depends(get_delivery_partner_service)]    


ShipmentServiceDep = Annotated[ShipmentService, Depends(get_shipment_service)]
SellerServiceDep = Annotated[SellerService, Depends(get_seller_service)]
