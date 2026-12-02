"""Medicine request and response schemas."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

MedicineType = Literal["tablet", "capsule", "syrup", "injection", "other"]


class MedicineBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    type: MedicineType = "tablet"
    instructions: str = Field(default="", max_length=2000)


class MedicineCreate(MedicineBase):
    pass


class MedicineUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    type: MedicineType | None = None
    instructions: str | None = Field(default=None, max_length=2000)


class MedicineResponse(MedicineBase):
    id: uuid.UUID
    patient_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
