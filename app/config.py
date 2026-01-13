from typing import Literal, Union
from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

_base_config = SettingsConfigDict(
    env_file="./.env",
    env_ignore_empty=True,
    env_file_encoding="utf-8",
    extra="ignore",
)

class AppSettings(BaseSettings):
    APP_NAME: str = "Shipplink"
    BASE_URL: str = "http://localhost:8000"
    ALLOWED_HOSTS: list[str] = ["*"]
    # APP_VERSION: str = "0.1.0"
    # DEBUG: bool = True
    # API_PREFIX: str = "/api/v1"

    model_config = _base_config

class DatabaseSettings(BaseSettings):
    POSTGRES_USER: str = ""
    POSTGRES_PASSWORD: str = ""
    POSTGRES_SERVER: str = ""
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = ""

    DATABASE_URL: str = ""

    REDIS_URL: str = ""
    REDIS_HOST: str = ""
    REDIS_PASSWORD: str = ""
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    CELERY_BROKER_DB: int = 8
    CELERY_RESULT_DB: int = 9



    model_config = _base_config

    @property
    def POSTGRES_URL(self) -> str:
        # conn_str = URL.create(
        #     'postgresql+asyncpg',
        #     username=self.POSTGRES_USER,
        #     password=self.POSTGRES_PASSWORD,
        #     host=self.POSTGRES_SERVER,
        #     database=self.POSTGRES_DB
        # )

        conn_str = f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}/{self.POSTGRES_DB}"
        return conn_str

        # return "postgresql+asyncpg://neondb_owner:npg_9GiL7cIWTnAP@ep-lively-wind-a4602atc-pooler.us-east-1.aws.neon.tech/neondb"

    
    @property
    def CELERY_BROKER_URL(self) -> str:

        # if(self.REDIS_URL):
        #     return f"self.REDIS_URL/{self.CELERY_BROKER_DB}"
            
        return f"rediss://default:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.CELERY_BROKER_DB}?ssl_cert_reqs=CERT_REQUIRED"

    @property
    def CELERY_RESULT_BACKEND(self) -> str:

        # if(self.REDIS_URL):
        #     return f"self.REDIS_URL/{self.CELERY_RESULT_DB}"
            
        return f"rediss://default:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.CELERY_RESULT_DB}?ssl_cert_reqs=CERT_REQUIRED"

    

class SecuritySettings(BaseSettings):
    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = ""

    model_config = _base_config


class MailpitSettings(BaseSettings):
    model_config = _base_config

    MAILPIT_USERNAME: str = ""
    MAILPIT_PASSWORD: str = ""

    MAILPIT_PORT: int = 1025
    MAILPIT_FROM: str
    MAILPIT_SERVER: str
    MAILPIT_FROM_NAME: str

    MAILPIT_STARTTLS: bool = False
    MAILPIT_SSL_TLS: bool = False
    MAILPIT_USE_CREDENTIALS: bool = False
    MAILPIT_VALIDATE_CERTS: bool = False

class GmailSettings(BaseSettings):
    model_config = _base_config

    GMAIL_USERNAME: str
    GMAIL_PASSWORD: str

    GMAIL_PORT: int = 587
    GMAIL_FROM: str
    GMAIL_SERVER: str ="smtp.gmail.com"
    GMAIL_FROM_NAME: str

    GMAIL_STARTTLS: bool = True
    GMAIL_SSL_TLS: bool = False
    GMAIL_USE_CREDENTIALS: bool = True
    GMAIL_VALIDATE_CERTS: bool = True

class SmtpSettings(BaseSettings):
    model_config = _base_config

    SMTP_USERNAME: str
    SMTP_PASSWORD: str

    SMTP_PORT: int = 587
    SMTP_FROM: str
    SMTP_SERVER: str ="sandbox.smtp.mailtrap.io"
    SMTP_FROM_NAME: str

    SMTP_STARTTLS: bool = True
    SMTP_SSL_TLS: bool = False
    SMTP_USE_CREDENTIALS: bool = True
    SMTP_VALIDATE_CERTS: bool = True


class TwilioSetting(BaseSettings):
    TWILIO_SID: str | None = None
    TWILIO_AUTH_TOKEN: str | None = None
    TWILIO_NUMBER: str | None = None

class NotificationSetting(TwilioSetting):
    MAIL_PROVIDER: Literal["gmail", "mailpit", "smtp"] = Field(default="smtp", exclude=True)

    @computed_field
    @property
    def provider(self) -> Union[GmailSettings, MailpitSettings, SmtpSettings]:
        provider_obj = {
            "gmail": GmailSettings(),
            "mailpit": MailpitSettings(),
            "smtp": SmtpSettings(),
        }[self.MAIL_PROVIDER]


        prefix = self.MAIL_PROVIDER.upper()
        mail_props = ["USERNAME","PASSWORD","SERVER","PORT","FROM","FROM_NAME","STARTTLS","SSL_TLS"]

        obj = {f"MAIL_{prop_name}": getattr(provider_obj, f"{prefix}_{prop_name}") for prop_name in mail_props}
        obj["USE_CREDENTIALS"] = getattr(provider_obj, f"{prefix}_USE_CREDENTIALS")
        obj["VALIDATE_CERTS"] = getattr(provider_obj, f"{prefix}_VALIDATE_CERTS")

        return obj


app_settings = AppSettings()
db_settings = DatabaseSettings()
security_settings = SecuritySettings()
notification_settings = NotificationSetting()