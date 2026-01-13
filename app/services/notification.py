from fastapi import BackgroundTasks
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from pydantic import EmailStr
from app.config import notification_settings
from app.utils import TEMPLATE_DIR
from twilio.rest import Client # type: ignore

class NotificationService:
    def __init__(self, tasks: BackgroundTasks):
        self.tasks = tasks
        self.fastmail = FastMail(
            ConnectionConfig(
                **notification_settings.provider,
                TEMPLATE_FOLDER=TEMPLATE_DIR
            )
        )

        self.twilio_client = Client(
            notification_settings.TWILIO_SID,
            notification_settings.TWILIO_AUTH_TOKEN,
        )

    async def send_email(self, recipient: list[EmailStr], subject: str, body: str):

        message = MessageSchema(
            recipients=recipient,
            subject=subject,
            body=body,
            subtype=MessageType.plain,
        )

        # await self.fastmail.send_message(message)
        # print("Email sent successfully!")

        self.tasks.add_task(
            self.fastmail.send_message,
            message
        )
    

    async def send_html_email(self, recipients: list[EmailStr], subject: str, context: dict, template_name: str):

        message = MessageSchema(
            recipients=recipients,
            subject=subject,
            template_body=context,
            subtype=MessageType.html,
        )

        self.tasks.add_task(
            self.fastmail.send_message,
            message,
            template_name=template_name
        )

    async def send_sms(self, to: str, body: str):
        message = self.twilio_client.messages.create(
            from_=notification_settings.TWILIO_NUMBER,
            to=to,
            body=body,
        )

        return message.sid

