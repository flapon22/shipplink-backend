from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Form, Request
from fastapi.templating import Jinja2Templates
# from app.api.dependencies import ServiceDep
from app.api.dependencies import LoggedPartnerDep, LoggedSellerDep, ShipmentServiceDep
from app.api.schemas.shipment import ShipmentCreate, ShipmentRead, ShipmentUpdate
from app.database.models import Shipment, TagName
from app.database.session import SessionDep
from app.utils import TEMPLATE_DIR


router = APIRouter(prefix="/shipment", tags=["shipment"])

## Jinja2 Template for HTML Response
templates = Jinja2Templates(TEMPLATE_DIR)

# ServiceDep = Annotated[ShipmentService, Depends()]

# @router.get("/shipment/latest")
# def get_latest_shipment():
#     id = max(shipments.keys())
#     return shipments[id]


@router.get("/", response_model=ShipmentRead)
async def get_shipment(id: UUID, _: LoggedPartnerDep, service: ShipmentServiceDep):

    return await service.get(id)


## Get all shipments by tag
@router.get("/tagged", response_model=list[ShipmentRead])
async def get_shipments_by_tag(tag_name: TagName, session: SessionDep):
    tag = await tag_name.tag(session)
    
    return tag.shipments



## Add a tag to a shipment
@router.get("/tag", response_model=ShipmentRead)
async def add_tag_to_shipment(
    id: UUID,
    tag_name: TagName,
    service: ShipmentServiceDep,
):
    return await service.add_tag(id, tag_name)


## Remove a tag from a shipment
@router.delete("/tag", response_model=ShipmentRead)
async def remove_tag_to_shipment(
    id: UUID,
    tag_name: TagName,
    service: ShipmentServiceDep,
):
    return await service.remove_tag(id, tag_name)

### Tracking details of shipment
@router.get("/track", response_model=ShipmentRead)
async def track_shipment(request: Request, id: UUID, service: ShipmentServiceDep):
    
    shipment = await service.get(id)
    
    context = shipment.model_dump()
    context["status"] = shipment.status
    context["partner"] = shipment.delivery_partner.name
    context["timeline"] = shipment.timeline
    context["timeline"].reverse()
    
    return templates.TemplateResponse(
        request=request,
        name="track.html",
        context=context
    )


@router.post("/", response_model=ShipmentRead)
async def submit_shipment(
    seller: LoggedSellerDep,
    shipment: ShipmentCreate,
    service: ShipmentServiceDep,
):
    return await service.add(shipment, seller)


@router.patch("/", response_model=ShipmentRead)
async def update_shipment(
    id: UUID,
    partner: LoggedPartnerDep,
    shipment_update: ShipmentUpdate,
    service: ShipmentServiceDep,
):

    # payload = shipment_update.model_dump(exclude_none=True)

    # if not payload:
    #     raise HTTPException(
    #         status_code=status.HTTP_400_BAD_REQUEST,
    #         detail="No fields to update provided!"
    #     )

    shipment = await service.update(id, shipment_update, partner)
    return shipment

# @router.delete("/")
# async def delete_shipment(id: UUID, service: ShipmentServiceDep) -> dict[str, str]:

#     try:
#         await service.get(id)
#     except Exception:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Given Id doesn't exist!"
#         )
    
#     return {"detail": "Shipment deleted successfully!"}

@router.get("/cancel", response_model=ShipmentRead)
async def delete_shipment(id: UUID, seller: LoggedSellerDep,  service: ShipmentServiceDep) -> Shipment:
    return await service.cancel(id, seller)

    

@router.get("/review", name="add_rating_form")
async def submit_review_form(request: Request, token: str):
    return templates.TemplateResponse(
        request=request,
        name="review.html",
        context={
            "review_url": f"{request.url_for("add_rating")}?token={token}",
        }
    )   


@router.post("/review", name="add_rating")
async def submit_review(
    token: str,
    rating: Annotated[int, Form(ge=1, le=5)],
    comment: Annotated[str, Form(max_length=500)],
    service: ShipmentServiceDep,
):
    await service.add_rate(token, rating, comment)
    return {"message": "Review submitted successfully!"}    

    

