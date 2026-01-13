from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.responses import JSONResponse


class FastShipError(Exception):
    """Base class for all Shipplink exceptions."""

    status = status.HTTP_400_BAD_REQUEST


class EntityNotFound(FastShipError):
    """ Entity is not found in the database."""

    status = status.HTTP_404_NOT_FOUND


class ClientNotAuthorized(FastShipError):
    """ Client is not authorized to perform this action."""

    status = status.HTTP_401_UNAUTHORIZED


class ClientNotVerified(FastShipError):
    """ Client has not verified their account."""

    status = status.HTTP_401_UNAUTHORIZED


class NothingToUpdate(FastShipError):
    """ There is nothing to update in the request."""

    status = status.HTTP_400_BAD_REQUEST


class BadCredentials(FastShipError):
    """ Provided credentials are invalid."""

    status = status.HTTP_401_UNAUTHORIZED


class InvalidToken(FastShipError):
    """ Token is invalid or expired."""

    status = status.HTTP_401_UNAUTHORIZED


class DeliveryPartnerNotAvailable(FastShipError):
    """ Delivery partner is not available for shipment."""

    status = status.HTTP_406_NOT_ACCEPTABLE


class DeliveryPartnerCapacityExceeded(FastShipError):
    """ Delivery partner's capacity is exceeded."""

    status = status.HTTP_406_NOT_ACCEPTABLE


def _get_handler(status: int, detail: str | None = None):
    def handler(request: Request, exception: Exception) -> Response:

        raise HTTPException(
            status_code=status,
            detail=detail,
        )

    return handler


def add_exception_handlers(app: FastAPI):
    for subclass in FastShipError.__subclasses__():
        app.add_exception_handler(
            subclass,
            _get_handler(subclass.status, subclass.__doc__),
        )

    @app.exception_handler(ResponseValidationError)
    def response_validation_error(request: Request, exception: Exception) -> Response:
        return JSONResponse(
            content={"detail": "Response has validation errors", "error": str(exception)},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    
    # @app.exception_handler(RequestValidationError)
    # async def validation_exception_handler(request: Request, exc: RequestValidationError):
    #     """
    #     Custom handler to transform Pydantic validation errors into a clean JSON format.
    #     """
    #     # Create a list of simpler error messages from the detailed 'exc.errors()'
    #     error_details = []
    #     for error in exc.errors():
    #         # Get the field path (e.g., ['body', 'price'])
    #         field_path = ".".join(map(str, error['loc'][1:]))
    #         error_details.append({
    #             "field": field_path,
    #             "message": field_path + " " + error['msg']
    #         })

    #     # Return a custom JSON response
    #     return JSONResponse(
    #         status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
    #         content=jsonable_encoder({
    #             "success": False,
    #             "error_count": len(error_details),
    #             "custom_errors": error_details,
    #         }),
    #     )
    

    @app.exception_handler(status.HTTP_500_INTERNAL_SERVER_ERROR)
    def internal_server_error_handler(request: Request, exception: Exception) -> Response:
        return JSONResponse(
            content={"detail": "Something went wrong", "error": str(exception)},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            headers={"X-Error": f"{exception}"},
        )

    # app.add_exception_handler(
    #     EntityNotFound,
    #     _get_handler(status.HTTP_404_NOT_FOUND, EntityNotFound.__doc__)
    # )

    # app.add_exception_handler(ClientNotAuthorized, app.exception_handlers.client_not_authorized)
    # app.add_exception_handler(ClientNotVerified, app.exception_handlers.client_not_verified)
    # app.add_exception_handler(NothingToUpdate, app.exception_handlers.nothing_to_update)
    # app.add_exception_handler(BadCredentials, app.exception_handlers.bad_credentials)
    # app.add_exception_handler(InvalidToken, app.exception_handlers.invalid_token)
    # app.add_exception_handler(DeliveryPartnerNotAvailable, app.exception_handlers.delivery_partner_not_available)
    # app.add_exception_handler(DeliveryPartnerCapacityExceeded, app.exception_handlers.delivery_partner_capacity_exceeded)
