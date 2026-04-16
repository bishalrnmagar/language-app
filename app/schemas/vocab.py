from pydantic import BaseModel


class VocabOut(BaseModel):
    id: int
    number: int | None = None
    english: str
    japanese: str
    meaning: str | None = None
    level: str | None = None
