from pydantic import BaseModel


class MarkReadRequest(BaseModel):
    vocab_id: int


class MarkGrammarReadRequest(BaseModel):
    grammar_id: int


class ProgressStats(BaseModel):
    total_studied: int
    by_level: dict[str, int]
