from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.workspace import WorkspaceRole


class WorkspaceCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
    )

    name: str = Field(
        min_length=2,
        max_length=100,
    )


class WorkspaceResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    name: str
    owner_id: int
    created_at: datetime


class WorkspaceUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=2, max_length=100)


class WorkspaceMemberCreate(BaseModel):
    email: EmailStr
    role: WorkspaceRole

    @field_validator("role")
    @classmethod
    def disallow_owner_role(cls, value: WorkspaceRole) -> WorkspaceRole:
        if value is WorkspaceRole.OWNER:
            raise ValueError("OWNER role cannot be assigned")
        return value


class WorkspaceMemberUpdate(BaseModel):
    role: WorkspaceRole

    @field_validator("role")
    @classmethod
    def disallow_owner_role(cls, value: WorkspaceRole) -> WorkspaceRole:
        if value is WorkspaceRole.OWNER:
            raise ValueError("OWNER role cannot be assigned")
        return value


class WorkspaceMemberResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    workspace_id: int
    user_id: int
    role: WorkspaceRole
