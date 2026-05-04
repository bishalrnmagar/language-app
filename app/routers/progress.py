from fastapi import APIRouter, Depends, HTTPException, Query

from app.dependencies import get_current_user, get_db
from app.schemas.progress import MarkKanjiReadRequest, MarkReadRequest
from app.services.progress import (
    get_progress_stats,
    get_studied_kanji,
    get_studied_vocab,
    mark_as_read,
    mark_kanji_as_read,
)
from supabase import Client

router = APIRouter(prefix="/progress", tags=["progress"])


@router.post("/read")
def mark_read(
    body: MarkReadRequest,
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    try:
        data = mark_as_read(db, user.id, body.vocab_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return {"data": data}


@router.post("/kanji/read")
def mark_kanji_read(
    body: MarkKanjiReadRequest,
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    try:
        data = mark_kanji_as_read(db, user.id, body.kanji_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return {"data": data}


@router.get("/kanji")
def get_kanji_progress(
    level: str | None = Query(None, description="Filter by JLPT level"),
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    data = get_studied_kanji(db, user.id, level=level)
    return {"data": data}


@router.get("/")
def get_progress(
    level: str | None = Query(None, description="Filter by JLPT level"),
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    data = get_studied_vocab(db, user.id, level=level)
    return {"data": data}


@router.get("/stats")
def stats(
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    return get_progress_stats(db, user.id)
