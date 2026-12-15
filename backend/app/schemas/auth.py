from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class LoginRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=1, max_length=256)


class UserCreateRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    username: str = Field(
        min_length=3,
        max_length=80,
        pattern=r"^[a-zA-Z0-9_.-]+$"
    )

    password: str = Field(
        min_length=12,
        max_length=256
    )

    role: Literal["ADMIN", "ANALYST", "VIEWER"]


class RefreshRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    refresh_token: str = Field(
        min_length=32,
        max_length=512
    )