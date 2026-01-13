from random import randint
from typing import Any, Optional
# from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.helpers import get_url_helper
from app.database.models import Shipment, ShipmentEvent, ShipmentStatus
from app.database.redis import add_shipment_verification_code
from app.services.base import BaseService
# from app.services.notification import NotificationService
from app.utils import generate_url_safe_token
from app.worker.tasks import send_html_email, send_sms

from rich import print, panel


class ShipmentEventService(BaseService):
    def __init__(self, session: AsyncSession,): # tasks: BackgroundTasks):
        super().__init__(ShipmentEvent, session)
        self.build_url = get_url_helper()
        # self.notification_service = NotificationService(tasks)

    async def add_event(
        self,
        shipment: Shipment,
        location: Optional[int] = None,
        status: Optional[ShipmentStatus] = None,
        description: Optional[str] = None,
    ) -> ShipmentEvent:
        
        # @todo: validate if last event is None
        if not location or not status: 
            last_event = await self.get_latest_event(shipment)

            if last_event is not None:
                location = location if location else last_event.location
                status = status if status else last_event.status

        new_event = ShipmentEvent(
            shipment_id=shipment.id,
            location=location,
            status=status,
            description=description
            if description
            else self._generate_description(status, location),
        )

        await self._notify(shipment, status)

        return await self._add(new_event)
    
    async def get_latest_event(self, shipment: Shipment) -> Optional[ShipmentEvent]:
        timeline = shipment.timeline
        timeline.sort(key=lambda event: event.created_at)
        return timeline[-1]
    
    def _generate_description(self, status: ShipmentStatus | None, location: int | None) -> str | None:
        match status:
            case ShipmentStatus.placed:
                return "assigned delivery partner."
            case ShipmentStatus.out_for_delivery:
                return "Shipment out for delivery."
            case ShipmentStatus.delivered:
                return "succesfully delivered."
            case ShipmentStatus.cancelled:
                return "Shipment cancelled by seller."
            case ShipmentStatus.in_transit:
                return f"scanned at {location}."
        return None

    # async def get_events_by_shipment_id(self, shipment_id: UUID) -> Sequence[ShipmentEvent]:
    #     result = await self.session.scalars(
    #         select(ShipmentEvent).where(ShipmentEvent.shipment_id == shipment_id)
    #     )
    #     return result.all()

    async def _notify(self, shipment: Shipment, status: ShipmentStatus | None):
        if status == ShipmentStatus.in_transit:
            return

        subject: str
        context: dict[str, Any] = {}
        template_name: str

        match status:
            case ShipmentStatus.placed:
                # print(panel.Panel(f"{self.build_url('track_shipment', id=shipment.id)}", border_style="bold green", title="Debug"))

                subject="Your Order is Shipped 🚛"
                context["seller_name"] = shipment.seller.name
                context["partner_name"] = shipment.delivery_partner.name
                context["track_url"] = self.build_url('track_shipment', id=shipment.id)
                template_name="mail_placed.html"

                # await self.notification_service.send_email(
                #     recipient=[shipment.client_contact_email],
                #     subject="Shipment Placed",
                #     body=f"Your order with {shipment.seller.name} is picked up by {shipment.delivery_partner.name} and is on its way to you.",
                # )

            case ShipmentStatus.out_for_delivery:

                code = randint(100_000, 999_999)
                await add_shipment_verification_code(str(shipment.id), code)
                if shipment.client_contact_phone:
                    ## await self.notification_service.send_sms
                    send_sms.delay(
                        to=shipment.client_contact_phone,
                        body=f"Your order is out for delivery. Use this code to verify your shipment: {code}"
                    )

                context["verification_code"] = code
                subject="Your Order is Arriving Soon 🛵"
                template_name = "mail_out_for_delivery.html"
                
            case ShipmentStatus.delivered:
                token = generate_url_safe_token({"id": str(shipment.id)})
                context["review_url"] = self.build_url('add_rating_form', token=token)
                context["seller_name"] = shipment.seller.name
                subject = "Your Order is Delivered ✅"
                template_name = "mail_delivered.html"

            case ShipmentStatus.cancelled:
                subject = "Your Order is Cancelled ❌"
                template_name = "mail_cancelled.html"

        
        ## await self.notification_service.send_html_email
        send_html_email.delay(
            recipients=[shipment.client_contact_email],
            subject=subject,
            context=context,
            template_name=template_name,
        )


    async def update_event(self, shipment_event: ShipmentEvent) -> ShipmentEvent:
        return await self._update(shipment_event)