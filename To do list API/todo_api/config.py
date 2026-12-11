from pathlib import Path

from pydantic import field_validator, Field
from sqlalchemy.engine import make_url
from pydantic_settings import BaseSettings,SettingsConfigDict

class Settings(BaseSettings):
    database_url:str
    key:str
    access_token_expire_minutes:int=30
    soft_delete_retention_days: int = Field(default=30, gt=0)
    retention_purge_interval_seconds: int = Field(default=60, ge=1)
    retention_purge_batch_size: int = Field(default=25, ge=1, le=100)
    smtp_host:str="smtp.gmail.com"
    smtp_port:int=587
    smtp_username:str
    smtp_password:str
    api_base_url:str="http://127.0.0.1:8000"


    model_config=SettingsConfigDict(env_file=Path(__file__).resolve().parent.parent / ".env")

    avatar_upload_dir:Path=(
        Path(__file__).resolve().parent/"uploads"/"avatars"
    )

    attachment_upload_dir: Path = (
        Path(__file__).resolve().parent
        / "private_uploads"
        / "task_attachments"
    )


    @field_validator("database_url")
    @classmethod
    def resolve_database_url(cls, value: str) -> str:
        url = make_url(value)

        if (
            url.get_backend_name() != "sqlite"
            or url.database in (None, "", ":memory:")
            or str(url.query.get("uri", "")).lower() in {"true", "1"}
        ):
            return value

        database_path = Path(url.database)

        if not database_path.is_absolute():
            # Preserve the existing database in the shared code practice directory.
            database_directory = Path(__file__).resolve().parents[2]
            database_path = (database_directory / database_path).resolve()
            url = url.set(database=database_path.as_posix())

        return url.render_as_string(hide_password=False)


    invitation_expire_hours: int = Field(
        default=168,
        gt=0,
    )

    invitation_delivery_lease_seconds: int = Field(
        default=120,
        ge=60,
    )

    invitation_delivery_max_attempts: int = Field(
        default=5,
        ge=1,
    )

    invitation_response_url: str = (
        "http://127.0.0.1:8000/invitations/respond"
    )


settings=Settings()
