from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.api.deps import HistoryDep
from app.models.schemas import (
    ConversationDetail,
    ConversationSummary,
    Page,
    QueryRunOut,
    SavedQueryIn,
    SavedQueryOut,
    SavedQueryPatch,
    Stats,
)

router = APIRouter(tags=["history"])

PageNo = Annotated[int, Query(ge=0)]
PageSize = Annotated[int, Query(ge=1, le=100)]


@router.get("/conversations", response_model=Page[ConversationSummary])
def list_conversations(
    svc: HistoryDep, page: PageNo = 0, page_size: PageSize = 20
) -> Page[ConversationSummary]:
    return svc.list_conversations(page, page_size)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(conversation_id: str, svc: HistoryDep) -> ConversationDetail:
    return svc.get_conversation(conversation_id)


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: str, svc: HistoryDep) -> Response:
    svc.delete_conversation(conversation_id)
    return Response(status_code=204)


@router.get("/history", response_model=Page[QueryRunOut])
def history(
    svc: HistoryDep,
    status: str | None = None,
    q: Annotated[str | None, Query(max_length=200)] = None,
    page: PageNo = 0,
    page_size: PageSize = 20,
) -> Page[QueryRunOut]:
    return svc.list_runs(status, q, page, page_size)


@router.get("/saved-queries", response_model=list[SavedQueryOut])
def list_saved(svc: HistoryDep) -> list[SavedQueryOut]:
    return svc.list_saved()


@router.post("/saved-queries", response_model=SavedQueryOut, status_code=201)
def create_saved(body: SavedQueryIn, svc: HistoryDep) -> SavedQueryOut:
    return svc.create_saved(body)


@router.patch("/saved-queries/{saved_id}", response_model=SavedQueryOut)
def rename_saved(saved_id: str, body: SavedQueryPatch, svc: HistoryDep) -> SavedQueryOut:
    return svc.rename_saved(saved_id, body.name or "")


@router.delete("/saved-queries/{saved_id}", status_code=204)
def delete_saved(saved_id: str, svc: HistoryDep) -> Response:
    svc.delete_saved(saved_id)
    return Response(status_code=204)


@router.get("/stats", response_model=Stats)
def stats(svc: HistoryDep) -> Stats:
    return svc.stats()
