from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.shared.schemas import Name

Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]
SlugIn = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class CategoryIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    slug: SlugIn | None = None
    description: Description | None = None
    parentId: str | None = None


class CategoryPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name | None = None
    slug: SlugIn | None = None
    description: Description | None = None
    parentId: str | None = None  # explicit null moves the category to the top level
