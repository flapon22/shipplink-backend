# from redis.asyncio import Redis
import ssl
import redis.asyncio as redis

from app.config import db_settings as settings

_token_blacklist = redis.from_url(
    settings.REDIS_URL,  # rediss://.../0?ssl_cert_reqs=CERT_REQUIRED
    decode_responses=True,
    socket_keepalive=True,
    ssl_cert_reqs=ssl.CERT_REQUIRED,
    health_check_interval=30,
    retry_on_timeout=True,
)

_shipment_verification_codes = redis.from_url(
    settings.REDIS_URL,  # rediss://.../0?ssl_cert_reqs=CERT_REQUIRED
    decode_responses=True,
    socket_keepalive=True,
    ssl_cert_reqs=ssl.CERT_REQUIRED,
    health_check_interval=30,
    retry_on_timeout=True,
)


# _token_blacklist = Redis(
#     host=settings.REDIS_HOST,
#     port=settings.REDIS_PORT,
#     decode_responses=True,
#     db=0,
# )

# _shipment_verification_codes = Redis(
#     host=settings.REDIS_HOST,
#     port=settings.REDIS_PORT,
#     decode_responses=True,
#     db=0
# )

async def add_jti_to_blacklist(jti: str):
    await _token_blacklist.set(jti, "blacklisted")


async def is_jti_blacklisted(jti: str) -> bool:
    return await _token_blacklist.exists(jti)

async def add_shipment_verification_code(shipment_id: str, code: int):
    await _shipment_verification_codes.set(shipment_id, code)  # Expires in 1 hour

async def get_shipment_verification_code(shipment_id: str):
    code = await _shipment_verification_codes.get(shipment_id)
    return code if code else None