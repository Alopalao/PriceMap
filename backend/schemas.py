from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)
    home_address: str = Field(alias="homeAddress", default="")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class CartItemRequest(BaseModel):
    item_id: str = Field(alias="itemId")
    quantity: int = Field(default=1, ge=1, le=50)


class PlanRequest(BaseModel):
    user_id: str = Field(alias="userId")
    items: list[CartItemRequest]


class SavePurchaseRequest(BaseModel):
    user_id: str = Field(alias="userId")
    plan: dict
    start_location: dict | None = Field(alias="startLocation", default=None)


class ParseGroceriesRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=3000)
