from fastapi import APIRouter, Depends, Query

from app.dependencies import get_current_user, get_db
from supabase import Client

router = APIRouter(prefix="/vocab", tags=["vocab"])


@router.get("/")
def list_vocab(
    level: str | None = Query(None, description="Filter by JLPT level (N1-N5)"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    query = db.table("vocab").select("*", count="exact")
    if level:
        query = query.eq("level", level.upper())
    query = query.order("number").range(offset, offset + limit - 1)
    res = query.execute()
    return {"data": res.data, "count": res.count}


@router.get("/{vocab_id}")
def get_vocab(
    vocab_id: int,
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    res = db.table("vocab").select("*").eq("id", vocab_id).single().execute()
    return res.data
