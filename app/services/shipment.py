from datetime import datetime, timedelta
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import ClientNotAuthorized, EntityNotFound, InvalidToken, NothingToUpdate
from app.database.models import DeliveryPartner, Review, Seller, Shipment, ShipmentStatus, TagName
from app.api.schemas.shipment import ShipmentCreate, ShipmentUpdate

from app.database.redis import get_shipment_verification_code
from app.services.partner import DeliveryPartnerService
from app.services.shipment_event import ShipmentEventService
from app.utils import decode_url_safe_token
from .base import BaseService



class ShipmentService(BaseService):
    def __init__(self, session: AsyncSession, partner_service: DeliveryPartnerService, event_service: ShipmentEventService):
        super() .__init__(Shipment, session)
        self.partner_service = partner_service
        self.event_service = event_service

    # async def get(self, id: UUID) -> Shipment | None:
    #     shipment = await self.session.get(Shipment, id)
    #     return shipment

    async def get(self, id: UUID) -> Shipment:

        shipment =  await self._get(id)

        if not shipment:
            raise EntityNotFound()
        
        return shipment
            

    async def add(self, shipment: ShipmentCreate, seller: Seller) -> Shipment:
        # Create a new shipment entry
        new_shipment = Shipment(
            **shipment.model_dump(),
            status=ShipmentStatus.placed,
            estimated_delivery=datetime.now() + timedelta(days=3),
            seller_id=seller.id,
        )

        partner = await self.partner_service.assign_shipment(new_shipment)
        new_shipment.delivery_partner_id = partner.id

        shipment_db = await self._add(new_shipment)
    
        event = await self.event_service.add_event(
            shipment=shipment_db,
            status=ShipmentStatus.placed,
            location=shipment_db.destination, # @todo: here should be seller.zip_code
            description=f"Shipment assigned to {partner.name}"
        )

        shipment_db.timeline.append(event)
        return shipment_db

    

    async def update(self, id: UUID, payload: ShipmentUpdate, partner: DeliveryPartner) -> Shipment:

        shipment_updated = await self.get(id)
        
        if shipment_updated.delivery_partner_id != partner.id:
            raise ClientNotAuthorized()

        updated_data = payload.model_dump(
            exclude_none=True,
            exclude={"verification_code"},
        )

        if not updated_data:
            raise NothingToUpdate()
        
        if payload.status == ShipmentStatus.delivered:
            code = await get_shipment_verification_code(str(shipment_updated.id))

            if not code or code != payload.verification_code:
                raise ClientNotAuthorized()
        
        if payload.estimated_delivery:
            shipment_updated.estimated_delivery = payload.estimated_delivery

        if len(updated_data) > 1 or not payload.estimated_delivery:
            await self.event_service.add_event(
                shipment=shipment_updated,
                **updated_data,
            )
        # shipment_updated.sqlmodel_update(payload)

        return await self._update(shipment_updated)

    # async def delete(self, id: UUID) -> None:
        # shipment = self.get(id)

        # if not shipment:
        #     raise Exception("Shipment not found")
        
        # await self.session.delete(shipment)
        # await self.session.commit()


    async def add_tag(self, id: UUID, tag_name: TagName) -> Shipment:

        shipment = await self.get(id)
        
        # tag = await self.session.get(TagName, tag_name)
        shipment.tags.append(await tag_name.tag(self.session))
        return await self._update(shipment)


    async def remove_tag(self, id: UUID, tag_name: TagName) -> Shipment:

        shipment = await self.get(id)
        
        # tag = await self.session.get(TagName, tag_name)
        try:
            shipment.tags.remove(await tag_name.tag(self.session))
        except ValueError:
            raise EntityNotFound()

        return await self._update(shipment)

    async def add_rate(self, token: str, rating: int, comment: str) -> None:
        token_data = decode_url_safe_token(token)

        if not token_data:
            raise InvalidToken()

        shipment_id = UUID(token_data["id"])
        shipment = await self.get(shipment_id)

        # if shipment.delivery_partner_id != review.delivery_partner_id:
        #     raise HTTPException(
        #         status_code=status.HTTP_403_FORBIDDEN,
        #         detail="You are not authorized to review this shipment",
        #     )
        
        new_review = Review(
            rating=rating,
            comment=comment or None,
            shipment_id=shipment.id,
        )

        self.session.add(new_review)
        await self.session.commit()


    async def cancel(self, id: UUID, seller: Seller) -> Shipment:
        # validate the seller
        shipment = await self.get(id)

        if shipment.seller_id != seller.id:
            print(seller.id, shipment.seller_id)
            raise ClientNotAuthorized()
        
        event = await self.event_service.add_event(
            shipment=shipment,
            status=ShipmentStatus.cancelled,
        )

        shipment.timeline.append(event)
        return shipment

    async def delete(self, id: UUID) -> None:
        item = await self.get(id)

        if item:
            await self._delete(item)

    # async def get_all(self) -> list[Shipment]:
    #     pass