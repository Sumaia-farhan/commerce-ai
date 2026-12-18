from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)]
SlugIn = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Tag = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=40)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Price = Annotated[int, Field(ge=0, le=100_000_000)]  # integer cents


class ProductIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title
    slug: SlugIn | None = None
    description: Description = ""
    categoryId: str
    tags: Annotated[list[Tag], Field(max_length=20)] = []
    featured: bool = False


class ProductPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title | None = None
    slug: SlugIn | None = None
    description: Description | None = None
    categoryId: str | None = None
    tags: Annotated[list[Tag], Field(max_length=20)] | None = None
    featured: bool | None = None
    status: Literal["draft", "active"] | None = None  # archiving is DELETE


class Attributes(BaseModel):
    model_config = ConfigDict(extra="forbid")
    color: Short | None = None
    size: Short | None = None


class VariantIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sku: str
    label: Title
    attributes: Attributes = Attributes()
    priceMinor: Price
    active: bool = True
    imageId: str | None = None
    lowStockThreshold: Annotated[int, Field(ge=0, le=100_000)] = 5

    @field_validator("sku")
    @classmethod
    def _sku(cls, v: str) -> str:
        v = v.strip().upper()
        if not v or len(v) > 64 or not all(ch.isalnum() and ch.isascii() or ch in "-_" for ch in v):
            raise ValueError("SKU must be 1-64 letters, digits, '-' or '_'")
        return v


class VariantPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")  # no stock fields: stock changes go through inventory adjustments
    label: Title | None = None
    attributes: Attributes | None = None
    priceMinor: Price | None = None
    active: bool | None = None
    imageId: str | None = None  # explicit null removes the image
