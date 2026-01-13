import ssl
from celery import Celery # type: ignore
from pydantic import EmailStr
from app.config import db_settings, notification_settings
from fastapi_mail import FastMail, ConnectionConfig, MessageSchema, MessageType
from app.utils import TEMPLATE_DIR
from asgiref.sync import async_to_sync
from twilio.rest import Client # type: ignore
from functools import lru_cache



# Celery = Celery('tasks', broker=db_settings.BROKER_URL, backend=db_settings.BACKEND_URL)

@lru_cache
def get_fast_mail() -> FastMail:
    return FastMail(
        ConnectionConfig(
            **notification_settings.provider,
            TEMPLATE_FOLDER=TEMPLATE_DIR
        )
    )

fm = get_fast_mail()
send_message = async_to_sync(fm.send_message)

@lru_cache
def get_twilio_client() -> Client:
    if not notification_settings.TWILIO_SID or not notification_settings.TWILIO_AUTH_TOKEN:
        raise RuntimeError("Twilio credentials not configured")
    
    return Client(
        notification_settings.TWILIO_SID,
        notification_settings.TWILIO_AUTH_TOKEN,
    )


app = Celery(
    "api_tasks",
    broker=db_settings.CELERY_BROKER_URL,
    backend=db_settings.CELERY_RESULT_BACKEND,
    broker_connection_retry_on_startup=True,
)


app.conf.broker_use_ssl = {"ssl_cert_reqs": ssl.CERT_REQUIRED}
app.conf.redis_backend_use_ssl = {"ssl_cert_reqs": ssl.CERT_REQUIRED}

# Prefijo para TODO lo que crea Kombu/Celery en Redis
app.conf.broker_transport_options = {"global_keyprefix": "celery:"}
app.conf.redis_backend_transport_options = {"global_keyprefix": "celery:"}


## Append new lines in the log file
# @app.task
# def add_log(log: str):
#     with open("logs.txt", "a") as f:
#         f.write(f"{log}\n")


## Append new lines in the log file
@app.task
def add_log(log: str):
    print(log, flush=True)


## defining selery task
@app.task
def send_email(
    recipient: list[str],
    subject: str,
    body: str
):
    message = MessageSchema(
        recipients=recipient,
        subject=subject,
        body=body,
        subtype=MessageType.plain,
    )

    send_message(message)
    return "Email sent successfully!"


@app.task
def send_html_email(recipients: list[EmailStr], subject: str, context: dict, template_name: str):

    message = MessageSchema(
        recipients=recipients,
        subject=subject,
        template_body=context,
        subtype=MessageType.html,
    )

    send_message(
        message,
        template_name=template_name
    )


@app.task
def send_sms(to: str, body: str):
    tw_client = get_twilio_client()
    message = tw_client.messages.create(
        from_=notification_settings.TWILIO_NUMBER,
        to=to,
        body=body,
    )

    return message.sid
