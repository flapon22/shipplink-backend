from time import perf_counter
from fastapi import FastAPI, Request
from fastapi.routing import APIRoute
from scalar_fastapi import get_scalar_api_reference # type: ignore
from contextlib import asynccontextmanager
from app.api.helpers import init_url_helper
from app.core.exceptions import add_exception_handlers
from app.database.session import create_db_tables
from app.api.router import master_router
from app.worker.tasks import add_log
from fastapi.middleware.cors import CORSMiddleware

from app.config import app_settings


@asynccontextmanager
async def lifespan_handler(app: FastAPI):
    await create_db_tables()
    yield
    print("Server stopped...")  # You can add more cleanup logic here if needed

def custom_generate_unique_id_function(route: APIRoute) -> str:
    return route.name

app = FastAPI(
    lifespan=lifespan_handler,
    title="Shipment Management",
    description="API for managing shipments, including creation, retrieval, updating, and deletion of shipment",
    version="1.0.0",
    # openapi_tags=[{"name": "shipments", "description": "Operations on shipments"}],
    generate_unique_id_function=custom_generate_unique_id_function
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.ALLOWED_HOSTS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(master_router)

add_exception_handlers(app)

# @app.middleware("http")
# async def custom_middleware(request: Request, call_next):
#     start = perf_counter()

#     response = await call_next(request)

#     end = perf_counter()
#     time_taken = round(end - start, 2)

#     add_log.delay(f"{request.method} {request.url} {response.status_code} {time_taken} seconds")

#     return response


init_url_helper(app)  # Initialize the URL helper function


# shipments = {
#     12701: {
#         "weight": 1.2,
#         "content": "glassware",
#         "status": "placed"
#     },
#     12702: {
#         "weight": 3.5,
#         "content": "books",
#         "status": "delivered"
#     },
#     12703: {
#         "weight": 0.8,
#         "content": "electronics",
#         "status": "in transit"
#     },
#     12704: {
#         "weight": 5.0,
#         "content": "furniture",
#         "status": "pending"
#     },
#     12705: {
#         "weight": 1.1,
#         "content": "clothing",
#         "status": "cancelled"
#     },
#     12706: {
#         "weight": 2.3,
#         "content": "toys",
#         "status": "placed"
#     },
#     12707: {
#         "weight": 4.7,
#         "content": "kitchenware",
#         "status": "delivered"
#     }
# }


@app.get("/scalar", include_in_schema=False)
def get_scalar_docs():
    return get_scalar_api_reference(
        openapi_url=app.openapi_url,
        title="Scalar API",
    )


# @app.get("/health")
# def health_check():
#     return {"status": "good"}