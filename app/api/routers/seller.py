from curses import panel
from typing import Annotated
from urllib import response
from fastapi import APIRouter, Depends, Form, Request
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.templating import Jinja2Templates
from pydantic import EmailStr
from app.api.schemas.shipment import ShipmentRead
from app.core.exceptions import EntityNotFound
from app.database.redis import add_jti_to_blacklist
from app.api.dependencies import LoggedSellerDep, SellerServiceDep, get_seller_access_token
from app.api.schemas.seller import SellerCreateSchema, SellerResponseSchema
from app.utils import TEMPLATE_DIR



router = APIRouter(prefix= "/seller", tags=["Seller"])

@router.post("/signup", response_model=SellerResponseSchema)
async def register_seller(seller: SellerCreateSchema, service: SellerServiceDep, request: Request):
    url = request.url_for("verify_seller_email")
    return await service.add(seller, str(url))


@router.post("/token")
async def login_seller(
    request_form: Annotated[OAuth2PasswordRequestForm, Depends()],
    service: SellerServiceDep,
):

    token = await service.token(
        email=request_form.username,
        password=request_form.password
    )

    return {"access_token": token, "token_type": "jwt"}


## Verify Seller Email
@router.get("/verify", name="verify_seller_email")
async def verify_seller_email(token: str, service: SellerServiceDep):
    await service.verify_email(token)
    return {"message": "Email verified successfully!"}


## reset Seller password Link
@router.get("/reset_password", name="reset_seller_password")
async def reset_seller_password(email: EmailStr, service: SellerServiceDep, request: Request):
    await service.send_password_reset_email(email, str(request.url_for("reset_password_form")))
    return {"message": f"Check {email} email for password reset instructions."}


##str(request.url_for("verify_password_change"))

### Password reset form
@router.get("/reset_password_form", name="reset_password_form")
async def reset_password_form(token: str, request: Request):

    templates = Jinja2Templates(TEMPLATE_DIR)
    url = str(request.url_for("verify_password_change"))

    return templates.TemplateResponse(
        request = request,
        name= "password/reset.html",
        context = {
            "reset_url": f"{url}?token={token}",
        }
    )


@router.get("/me", response_model=SellerResponseSchema)
async def get_seller(seller: LoggedSellerDep):
    return seller


@router.post("/get_shipments", response_model=list[ShipmentRead])
async def get_seller_shipments(seller: LoggedSellerDep):

    try:
        shipments = seller.shipments
        return shipments

    except Exception as e:
        raise EntityNotFound("No shipments found for this seller.")
    


## reset Seller password
@router.post("/change_password", name="verify_password_change")
async def verify_password_change(
    token: str,
    request: Request,
    password: Annotated[str, Form()],
    service: SellerServiceDep,
):
    is_success = await service.reset_password(token, password)

    templates = Jinja2Templates(TEMPLATE_DIR)

    # return {"message": "Password changed successfully!"}

    return templates.TemplateResponse(
        request = request,
        name = "password/reset_success.html" if is_success else "password/reset_failed.html",
    )

# @router.get("/dashboard")
# async def get_dashboard(token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep) -> Seller | None:

#     decoded_token = decode_access_token(token)

#     if not decoded_token:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Invalid or expired token"
#         )
    
#     seller = await session.get(Seller, decoded_token["user"]["id"])

#     return seller


## Logout Seller
@router.post("/logout")
async def logout_seller(token: Annotated[dict, Depends(get_seller_access_token)]):
    await add_jti_to_blacklist(token["jti"])
    return {"message": "Successfully logged out"}