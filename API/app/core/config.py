from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):

    mongo_uri: str = Field(..., alias="MONGO_URI")

    mongo_db: str = Field("edu_crm", alias="MONGO_DB")
    jwt_secret: str = Field(..., alias="JWT_SECRET")
    jwt_alg:  str = Field("HS256",alias="JWT_ALG")
    jwt_aud: str = Field("api",alias="JWT_AUD")
    jwt_expires_min: int = Field(60, alias="JWT_EXPIRES_MIN")
    jwt_public_key: str =Field("JWT_PUBLIC_KEY") # PEM cuando uses RS256
    redis_url: str = Field(..., alias="REDIS_URL")
    rate_limit_rpm: int = Field(120, alias="RATE_LIMIT_RPM")
    app_name:str = Field("edu-crm-api", alias="APP_NAME")
    # Para enviar correos de sengrid
    sendgrid_api_key: str = Field(..., alias="SENDGRID_API_KEY")  # ✅ nombre correcto
    mail_from: str = Field(..., alias="MAIL_FROM")
    mail_from_name: str = Field(..., alias="MAIL_FROM_NAME")
    frontend_verify_url: str = Field(..., alias='FRONTEND_VERIFY_URL')

    class Config:
        env_file=".env"
        extra = "ignore"

settings = Settings()

