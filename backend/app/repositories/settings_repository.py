from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.user_setting import UserSetting


class SettingsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def upsert(self, entity: UserSetting) -> UserSetting:
        existing = await self.get(entity.setting_key)
        if existing:
            existing.setting_value = entity.setting_value
            existing.is_encrypted = entity.is_encrypted
            existing.metadata_json = entity.metadata_json
            entity = existing
        else:
            self.session.add(entity)
        await self.session.commit()
        await self.session.refresh(entity)
        return entity

    async def get(self, setting_key: str) -> UserSetting | None:
        result = await self.session.execute(
            select(UserSetting).where(UserSetting.setting_key == setting_key)
        )
        return result.scalar_one_or_none()

