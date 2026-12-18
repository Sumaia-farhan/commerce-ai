from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints

from app.shared.schemas import Name

# Upper bound stops very long inputs from making Argon2 expensive.
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]


class RegisterIn(BaseModel):
    model_config = ConfigDict(extra="forbid")  # no role, status or other privileged fields
    email: EmailStr
    password: Password
    fullName: Name


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]
