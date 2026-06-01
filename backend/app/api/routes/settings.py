from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.session import get_db_session
from backend.app.models.user_setting import UserSetting
from backend.app.repositories.settings_repository import SettingsRepository
from backend.app.schemas.settings import SettingResponse, SettingUpdateRequest
from backend.app.core.config import get_settings
from backend.app.core.security import SecretManager

router = APIRouter()


@router.post("", response_model=SettingResponse)
async def upsert_setting(
    payload: SettingUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> SettingResponse:
    secret_manager = SecretManager(get_settings())
    value = secret_manager.encrypt(payload.setting_value) if payload.encrypt else payload.setting_value
    entity = UserSetting(
        setting_key=payload.setting_key,
        setting_value=value,
        is_encrypted="true" if payload.encrypt else "false",
        metadata_json=payload.metadata_json,
    )
    saved = await SettingsRepository(session).upsert(entity)
    return SettingResponse(
        setting_key=saved.setting_key,
        setting_value=saved.setting_value,
        is_encrypted=saved.is_encrypted,
        metadata_json=saved.metadata_json,
    )

