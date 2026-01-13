from sqlalchemy import select
from app.api.schemas.delivery_partner import DeliveryPartnerCreateSchema
from app.core.exceptions import DeliveryPartnerNotAvailable
from app.database.models import DeliveryPartner, Location, ServiceableLocation, Shipment
from app.services.user import UserService
from sqlalchemy.ext.asyncio import AsyncSession


class DeliveryPartnerService(UserService): 
    def __init__(self, session: AsyncSession):
        super() .__init__(DeliveryPartner, session)

    async def add(self, partner_data: DeliveryPartnerCreateSchema, url: str) -> DeliveryPartner:
        partner: DeliveryPartner = await self._add_user(partner_data.model_dump(exclude={"serviceable_zip_codes"}), url)

        for zip_code in partner_data.serviceable_zip_codes:
            location = await self.session.get(Location, zip_code)

            if not location:
                location = Location(zip_code=zip_code)

            partner.serviceable_locations.append(location)

        return await self._update(partner)
    

    async def add_many(self, partners: list[dict]) -> None:
        try:

            partners_clean = [{k: v for k, v in p.items() if k != "serviceable_zip_codes"} for p in partners]
            partnerZipMap = {p["email"]: p["serviceable_zip_codes"] for p in partners}

            parttemp: list[DeliveryPartner] = await self._ensure_users(partners_clean)

            for partner in parttemp:
                zips = partnerZipMap.get(partner.email, [])

                for zip_code in zips:
                    location = await self.session.get(Location, zip_code)

                    if not location:
                        location = Location(zip_code=zip_code)
                        self.session.add(location)
                        await self.session.flush()

                    link = ServiceableLocation(
                        partner_id=partner.id,
                        location_id=zip_code,
                    )

                    self.session.add(link)

            await self.session.commit()
                
        except Exception as e:
            print(f"[red]Error ensuring partners: {e}[/red]")
            raise e
    
    async def get_partners_by_zipcode(self, zipcode: int):

        # result = await self.session.scalars(
        #     select(DeliveryPartner)
        #     .join(ServiceableLocation, DeliveryPartner.id == ServiceableLocation.partner_id)
        #     .join(Location, ServiceableLocation.location_id == Location.zip_code)
        #     .where(Location.zip_code == zipcode)
        # )
        
        # return result.all()

        result = await self.session.scalars(
            select(DeliveryPartner)
            .join(DeliveryPartner.serviceable_locations)
            .where(getattr(Location, "zip_code") == zipcode)
        )

        return result.all()
    
    async def assign_shipment(self, shipment: Shipment):
        eligible_partners = await self.get_partners_by_zipcode(shipment.destination)

        for partner in eligible_partners:
            if partner.current_handling_capacity > 0:
                partner.shipments.append(shipment)
                return partner
            
        raise DeliveryPartnerNotAvailable()

    async def update(self, partner: DeliveryPartner):
        return await self._update(partner)
    
    async def token(self, email, password):
        # Validate the Credentials
        return await self._generate_token(email, password)