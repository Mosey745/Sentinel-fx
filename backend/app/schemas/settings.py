from pydantic import BaseModel, Field


class SettingUpdateRequest(BaseModel):
    setting_key: str
    setting_value: str
    encrypt: bool = False
    metadata_json: dict = Field(default_factory=dict)


class SettingResponse(BaseModel):
    setting_key: str
    setting_value: str | None
    is_encrypted: str
    metadata_json: dict
