from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
OperationId = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9_-]{8,64}$")]


class AdjustmentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    delta: Annotated[int, Field(ge=-100_000, le=100_000)]
    reason: Reason
    operationId: OperationId  # client-generated, makes retries safe


class InventoryPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lowStockThreshold: Annotated[int, Field(ge=0, le=100_000)]
