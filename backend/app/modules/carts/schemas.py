from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Quantity = Annotated[int, Field(ge=1, le=10)]


class CartItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    variantId: str
    quantity: Quantity = 1


class CartItemPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quantity: Quantity
    version: Annotated[int, Field(ge=0)]


class QuoteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    deliveryMethod: Literal["delivery", "pickup"]
