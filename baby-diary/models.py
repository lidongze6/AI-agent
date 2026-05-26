from pydantic import BaseModel


class RecordOut(BaseModel):
    id: int
    date: str
    text: str
    photo_filename: str
    created_at: str


class RecordUpdate(BaseModel):
    date: str | None = None
    text: str | None = None
