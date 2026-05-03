from pydantic import BaseModel


class GrammarOut(BaseModel):
    id: int
    number: int | None = None
    grammar_point: str
    structure: str | None = None
    meaning: str
    example_ja: str | None = None
    example_en: str | None = None
    level: str | None = None
