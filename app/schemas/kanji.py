from pydantic import BaseModel


class KanjiOut(BaseModel):
    id: int
    number: int | None = None
    kanji: str
    onyomi: str | None = None
    kunyomi: str | None = None
    meaning: str
    level: str | None = None
