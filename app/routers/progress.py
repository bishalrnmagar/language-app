from fastapi import APIRouter, Depends, Query

from app.dependencies import get_current_user, get_db
from app.schemas.progress import MarkGrammarReadRequest, MarkReadRequest
from app.services.grammar import (
    get_grammar_stats,
    get_studied_grammar,
    mark_grammar_read,
)
from app.services.progress import (
    get_progress_stats,
    get_studied_vocab,
    mark_as_read,
)
from supabase import Client

router = APIRouter(prefix="/progress", tags=["progress"])


@router.post("/read")
def mark_read(
    body: MarkReadRequest,
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    data = mark_as_read(db, user.id, body.vocab_id)
    return {"data": data}


@router.get("/")
def get_progress(
    level: str | None = Query(None, description="Filter by JLPT level"),
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    data = get_studied_vocab(db, user.id, level=level)
    return {"data": data}


@router.post("/grammar/read")
def mark_grammar(
    body: MarkGrammarReadRequest,
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    data = mark_grammar_read(db, user.id, body.grammar_id)
    return {"data": data}


@router.get("/grammar")
def get_grammar_progress(
    level: str | None = Query(None, description="Filter by JLPT level"),
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    data = get_studied_grammar(db, user.id, level=level)
    return {"data": data}


@router.get("/grammar/stats")
def grammar_stats(
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    return get_grammar_stats(db, user.id)


@router.get("/stats")
def stats(
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    return get_progress_stats(db, user.id)
