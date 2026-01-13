from http.client import HTTPException
from typing import Annotated
from fastapi import APIRouter, Depends, Request, Form
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import EmailStr
from app.api.schemas.shipment import ShipmentRead
from app.core.exceptions import EntityNotFound, NothingToUpdate, ClientNotVerified
from app.database.redis import add_jti_to_blacklist
from app.api.dependencies import DeliveryPartnerServiceDep, LoggedPartnerDep, get_partner_access_token
from fastapi.templating import Jinja2Templates
from app.utils import TEMPLATE_DIR
from app.api.schemas.delivery_partner import DeliveryPartnerCreateSchema, DeliveryPartnerResponseSchema, DeliveryPartnerUpdateSchema


router = APIRouter(prefix= "/partner", tags=["Delivery Partner"])

### Register Delivery Partner
@router.post("/signup", response_model=DeliveryPartnerResponseSchema)
async def register_delivery_partner(partner: DeliveryPartnerCreateSchema, service: DeliveryPartnerServiceDep, request: Request):
    url = request.url_for("verify_delivery_partner_email")
    return await service.add(partner, str(url))


@router.post("/token")
async def login_delivery_partner(
    request_form: Annotated[OAuth2PasswordRequestForm, Depends()],
    service: DeliveryPartnerServiceDep,
):

    token = await service.token(
        request_form.username,
        request_form.password
    )

    return {"access_token": token, "token_type": "jwt"}

@router.get("/verify", name="verify_delivery_partner_email")
async def verify_delivery_partner_email(token: str, service: DeliveryPartnerServiceDep):
    await service.verify_email(token)
    return {"message": "Email verified successfully!"}


## reset Seller password Link
@router.get("/reset_password", name="reset_partner_password")
async def reset_seller_password(email: EmailStr, service: DeliveryPartnerServiceDep, request: Request):

    print(str(request.url_for("reset_partner_password_form")))
    await service.send_password_reset_email(email, str(request.url_for("reset_partner_password_form")))
    return {"message": f"Check {email} email for password reset instructions."}


### Password reset form
@router.get("/reset_password_form", name="reset_partner_password_form")
async def reset_password_form(token: str, request: Request):

    templates = Jinja2Templates(TEMPLATE_DIR)
    url = str(request.url_for("verify_partner_password_change"))

    return templates.TemplateResponse(
        request = request,
        name= "password/reset.html",
        context = {
            "reset_url": f"{url}?token={token}",
        }
    )

@router.get("/me", response_model=DeliveryPartnerResponseSchema)
async def get_partner(partner: LoggedPartnerDep):
    return partner


@router.post("/get_shipments", response_model=list[ShipmentRead])
async def get_partner_shipments(partner: LoggedPartnerDep):

    try:
        shipments = partner.shipments
        return shipments
    
    except Exception as e:
        raise EntityNotFound("No shipments found for this partner.")

    


## reset partner password
@router.post("/change_password", name="verify_partner_password_change")
async def verify_password_change(
    token: str,
    request: Request,
    password: Annotated[str, Form()],
    service: DeliveryPartnerServiceDep,
):
    is_success = await service.reset_password(token, password)

    templates = Jinja2Templates(TEMPLATE_DIR)

    # return {"message": "Password changed successfully!"}

    return templates.TemplateResponse(
        request = request,
        name = "password/reset_success.html" if is_success else "password/reset_failed.html",
    )



@router.post("/update", response_model=DeliveryPartnerResponseSchema)
async def update_delivery_partner(
    partner_update: DeliveryPartnerUpdateSchema,
    partner: LoggedPartnerDep,
    service: DeliveryPartnerServiceDep
):
    
    payload = partner_update.model_dump(exclude_none=True)

    if not payload:
        raise NothingToUpdate()
    
    # return await service.update(partner)
    return await service.update(
        partner.sqlmodel_update(payload)
    )


## Logout Seller
@router.post("/logout")
async def logout_delivery_partner(token: Annotated[dict, Depends(get_partner_access_token)]):
    await add_jti_to_blacklist(token["jti"])
    return {"message": "Successfully logged out"}