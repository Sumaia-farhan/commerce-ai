from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.shared.schemas import Name, Phone


class ProfilePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")  # role and status are not editable here
    fullName: Name | None = None
    phone: Phone | None = None


class AdminUserPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["customer", "staff", "admin"] | None = None
    status: Literal["active", "disabled"] | None = None
