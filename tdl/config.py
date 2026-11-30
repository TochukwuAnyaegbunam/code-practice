from pathlib import Path
from pydantic_settings import BaseSettings,SettingsConfigDict

class Settings(BaseSettings):
    database_url:str
    key:str
    access_token_expire_minutes:int=30
    smtp_host:str="smtp.gmail.com"
    smtp_port:int=587
    smtp_username:str
    smtp_password:str
    api_base_url:str="http://127.0.0.1:8000"


    model_config=SettingsConfigDict(env_file=Path(__file__).resolve().parent/".env")

    avatar_upload_dir:Path=(
        Path(__file__).resolve().parent/"uploads"/"avatars"
    )

    attachment_upload_dir: Path = (
        Path(__file__).resolve().parent
        / "private_uploads"
        / "task_attachments"
    )


settings=Settings()