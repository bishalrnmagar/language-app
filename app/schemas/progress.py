from pydantic import BaseModel


class MarkReadRequest(BaseModel):
    vocab_id: int


class MarkKanjiReadRequest(BaseModel):
    kanji_id: int



class ProgressStats(BaseModel):
    total_studied: int
    by_level: dict[str, int]
