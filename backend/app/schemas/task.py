from pydantic import BaseModel
from datetime import datetime


class TaskResponse(BaseModel):
    id: int | str
    title: str
    due_date: datetime | None
    status: str
    document_id: int | None = None
    source: str | None = None
    
    class Config:
        from_attributes = True


class TaskUpdate(BaseModel):
    status: str


class TaskCreate(BaseModel):
    title: str
    due_date: datetime | None = None
