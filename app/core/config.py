from pydantic import (
    Field,
    field_validator,
    model_validator,
)

from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


class Config(BaseSettings):
    HOST: str
    PORT: int

    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    DATABASE_URL: str

    REDIS_HOST: str
    REDIS_PORT: int
    REDIS_PASSWORD: str
    REDIS_DB: int

    JWT_SECRET: str
    JWT_ALGORITHM: str
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int

    REFRESH_TOKEN_EXPIRE_DAYS: int
    REFRESH_COOKIE_NAME: str
    COOKIE_SECURE: bool

    SYSTEM_ADMIN_USERNAME: str = Field(
        min_length=3,
        max_length=64,
    )

    SYSTEM_ADMIN_PASSWORD: str = Field(
        min_length=8,
        max_length=128,
    )

    INVITATION_DEFAULT_EXPIRE_HOURS: int = Field(
        default=72,
        ge=1,
        le=720,
    )

    INVITATION_MAX_EXPIRE_HOURS: int = Field(
        default=720,
        ge=1,
        le=8760,
    )

    INVITATION_TOKEN_BYTES: int = Field(
        default=32,
        ge=32,
        le=64,
    )

    # Opt-in SSO compatibility; numeric ERP IDs and ERP RBAC remain authoritative.
    PLATFORM_OIDC_ENABLED: bool = False
    PLATFORM_DEVELOPMENT: bool = False
    PLATFORM_CORE_API: str = ""
    PLATFORM_OIDC_ISSUER: str = ""
    PLATFORM_OIDC_AUDIENCE: str = "xarionix-erp"
    PLATFORM_OIDC_CLIENT_ID: str = ""
    PLATFORM_MANAGED_TRANSPORT: bool = False
    PLATFORM_CORE_INTERNAL: bool = False

    @model_validator(mode="after")
    def validate_platform(self) -> "Config":
        if self.PLATFORM_OIDC_ENABLED:
            from core.platform_urls import validate_platform_url
            for url in (self.PLATFORM_CORE_API, self.PLATFORM_OIDC_ISSUER):
                validate_platform_url(url, self.PLATFORM_DEVELOPMENT)
            if not self.PLATFORM_CORE_API.endswith("/api/v1"):
                raise ValueError("PLATFORM_CORE_API must end in /api/v1")
            if not self.PLATFORM_OIDC_CLIENT_ID or self.PLATFORM_OIDC_AUDIENCE != "xarionix-erp":
                raise ValueError("Explicit browser client and dedicated ERP audience required")
            if self.PLATFORM_MANAGED_TRANSPORT and not self.PLATFORM_OIDC_ISSUER.endswith("/realms/xarionix"):
                raise ValueError("Managed transport requires the xarionix realm")
        return self

    MAP_TILES_ENABLED: bool = False
    MAP_TILES_SIGNING_SECRET: str = Field(
        default="",
        max_length=256,
    )
    MAP_TILE_SESSION_TTL_SECONDS: int = Field(
        default=600,
        ge=60,
        le=3600,
    )
    MAP_MAX_BUILDINGS_PER_VIEWPORT: int = Field(
        default=2000,
        ge=100,
        le=10000,
    )
    MAP_DEFAULT_LATITUDE: float = Field(
        default=55.7558,
        ge=-90,
        le=90,
    )
    MAP_DEFAULT_LONGITUDE: float = Field(
        default=37.6176,
        ge=-180,
        le=180,
    )
    MAP_DEFAULT_ZOOM: float = Field(
        default=10,
        ge=0,
        le=20,
    )


    @model_validator(mode="after")
    def validate_invitation_expiration(
        self,
    ) -> "Config":
        if (
            self.INVITATION_DEFAULT_EXPIRE_HOURS
            > self.INVITATION_MAX_EXPIRE_HOURS
        ):
            raise ValueError(
                "Default invitation expiration cannot "
                "exceed maximum invitation expiration"
            )

        if self.MAP_TILES_ENABLED:
            secret = self.MAP_TILES_SIGNING_SECRET
            if len(secret) < 24:
                raise ValueError(
                    "MAP_TILES_SIGNING_SECRET must contain at least "
                    "24 characters when map tiles are enabled"
                )

            unpadded_secret = secret.rstrip("=")
            padding = secret[len(unpadded_secret):]
            if (
                not unpadded_secret
                or len(padding) > 2
                or not all(
                    character.isalnum() or character in "_-"
                    for character in unpadded_secret
                )
            ):
                raise ValueError(
                    "MAP_TILES_SIGNING_SECRET must be URL-safe Base64 "
                    "with no more than two trailing equals signs"
                )

        return self


    @field_validator(
        "SYSTEM_ADMIN_USERNAME"
    )
    @classmethod
    def normalize_system_admin_username(
        cls,
        value: str,
    ) -> str:
        value = (
            value.strip()
            .lower()
        )

        if not value:
            raise ValueError(
                "System administrator username "
                "cannot be empty"
            )

        return value

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra='allow',
        hide_input_in_errors=True
    )

config = Config()
