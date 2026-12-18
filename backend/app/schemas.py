from datetime import datetime

from pydantic import BaseModel


class ReminderCreate(BaseModel):
    title: str
    remind_at: datetime
    recurrence: str | None = None
    recurrence_day: int | None = None


class ReminderUpdate(BaseModel):
    title: str
    remind_at: datetime
    completed: bool
    recurrence: str | None = None
    recurrence_day: int | None = None


class NaturalReminderCreate(BaseModel):
    text: str


class NoteCreate(BaseModel):
    content: str

class MemoryRequest(BaseModel):
    message: str