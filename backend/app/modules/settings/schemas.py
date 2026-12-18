from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.shared.schemas import Name


class SettingsPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name | None = None
    currency: Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")] | None = None
    timezone: str | None = None
    shippingFeeMinor: Annotated[int, Field(ge=0, le=1_000_000)] | None = None
    aiEnabled: bool | None = None
    dailyAiLimit: Annotated[int, Field(ge=0, le=10_000)] | None = None

    @field_validator("timezone")
    @classmethod
    def _valid_timezone(cls, v: str | None) -> str | None:
        if v is not None:
            try:
                ZoneInfo(v)
            except (ZoneInfoNotFoundError, ValueError):
                raise ValueError("Unknown timezone") from None
        return v
