"""Persistence for conversations, query runs and saved queries (application database)."""

import logging
import uuid
from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.db.orm import Conversation, Message, QueryRun, SavedQuery
from app.models.schemas import (
    ConversationDetail,
    ConversationSummary,
    MessageOut,
    Page,
    ProviderStat,
    QueryRunOut,
    SavedQueryIn,
    SavedQueryOut,
    Stats,
)

logger = logging.getLogger(__name__)

SessionFactory = Callable[[], AbstractContextManager[Session]]
CONTEXT_TURNS = 4


def _id(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError:
        raise NotFoundError("Not found") from None


def _run_out(r: QueryRun) -> QueryRunOut:
    return QueryRunOut(
        id=str(r.id),
        conversation_id=str(r.conversation_id) if r.conversation_id else None,
        question=r.question,
        sql=r.sql,
        provider=r.provider,
        model=r.model,
        status=r.status,
        error_code=r.error_code,
        error_message=r.error_message,
        row_count=r.row_count,
        duration_ms=r.duration_ms,
        llm_latency_ms=r.llm_latency_ms,
        created_at=r.created_at.isoformat(),
    )


def _saved_out(q: SavedQuery) -> SavedQueryOut:
    return SavedQueryOut(
        id=str(q.id),
        name=q.name,
        question=q.question,
        sql=q.sql,
        chart_spec=q.chart_spec,
        created_at=q.created_at.isoformat(),
    )


class HistoryService:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._session = session_factory

    # ---- conversations ----
    def start_or_continue(self, conversation_id: str | None, first_question: str) -> str:
        with self._session() as s:
            if conversation_id:
                conv = s.get(Conversation, _id(conversation_id))
                if conv is None:
                    raise NotFoundError("Conversation not found")
                return str(conv.id)
            conv = Conversation(title=first_question.strip()[:80] or "New conversation")
            s.add(conv)
            s.commit()
            return str(conv.id)

    def recent_turns(
        self, conversation_id: str, limit: int = CONTEXT_TURNS
    ) -> list[tuple[str, str]]:
        """Last ``limit`` (question, sql) pairs, oldest first, for follow-up prompts."""
        with self._session() as s:
            rows = s.scalars(
                select(Message)
                .where(Message.conversation_id == _id(conversation_id))
                .order_by(Message.created_at.desc())
                .limit(limit * 2)
            ).all()
        ordered = list(reversed(rows))
        turns: list[tuple[str, str]] = []
        question = ""
        for m in ordered:
            if m.role == "user":
                question = m.content
            elif m.sql:
                turns.append((question, m.sql))
        return turns[-limit:]

    def add_exchange(self, conversation_id: str, question: str, sql: str, explanation: str) -> str:
        """Store the user question and the assistant reply; returns the assistant message id."""
        with self._session() as s:
            conv = s.get(Conversation, _id(conversation_id))
            if conv is None:
                raise NotFoundError("Conversation not found")
            # Explicit, strictly increasing timestamps keep the user/assistant order stable.
            now = datetime.now(UTC)
            s.add(Message(conversation_id=conv.id, role="user", content=question, created_at=now))
            reply = Message(
                created_at=now + timedelta(microseconds=1),
                conversation_id=conv.id,
                role="assistant",
                content=explanation,
                sql=sql,
                explanation=explanation,
            )
            s.add(reply)
            conv.updated_at = now + timedelta(microseconds=1)
            s.commit()
            return str(reply.id)

    def list_conversations(self, page: int, page_size: int) -> Page[ConversationSummary]:
        with self._session() as s:
            total = s.scalar(select(func.count()).select_from(Conversation)) or 0
            counts = (
                select(Message.conversation_id, func.count().label("n"))
                .group_by(Message.conversation_id)
                .subquery()
            )
            rows = s.execute(
                select(Conversation, func.coalesce(counts.c.n, 0))
                .outerjoin(counts, counts.c.conversation_id == Conversation.id)
                .order_by(Conversation.updated_at.desc())
                .offset(page * page_size)
                .limit(page_size)
            ).all()
            items = [
                ConversationSummary(
                    id=str(c.id),
                    title=c.title,
                    created_at=c.created_at.isoformat(),
                    updated_at=c.updated_at.isoformat(),
                    message_count=int(n),
                )
                for c, n in rows
            ]
        return Page(items=items, total=total, page=page, page_size=page_size)

    def get_conversation(self, conversation_id: str) -> ConversationDetail:
        with self._session() as s:
            conv = s.get(Conversation, _id(conversation_id))
            if conv is None:
                raise NotFoundError("Conversation not found")
            return ConversationDetail(
                id=str(conv.id),
                title=conv.title,
                created_at=conv.created_at.isoformat(),
                updated_at=conv.updated_at.isoformat(),
                messages=[
                    MessageOut(
                        id=str(m.id),
                        role=m.role,
                        content=m.content,
                        sql=m.sql,
                        explanation=m.explanation,
                        created_at=m.created_at.isoformat(),
                    )
                    for m in conv.messages
                ],
            )

    def delete_conversation(self, conversation_id: str) -> None:
        with self._session() as s:
            conv = s.get(Conversation, _id(conversation_id))
            if conv is None:
                raise NotFoundError("Conversation not found")
            s.delete(conv)
            s.commit()

    # ---- query runs ----
    def record_run(
        self,
        *,
        sql: str,
        status: str,
        question: str | None = None,
        conversation_id: str | None = None,
        provider: str | None = None,
        model: str | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
        row_count: int | None = None,
        duration_ms: int | None = None,
        llm_latency_ms: int | None = None,
    ) -> str | None:
        """Best effort: history must never break a query, so failures are logged, not raised."""
        try:
            with self._session() as s:
                run = QueryRun(
                    conversation_id=_id(conversation_id) if conversation_id else None,
                    question=question,
                    sql=sql,
                    provider=provider,
                    model=model,
                    status=status,
                    error_code=error_code,
                    error_message=(error_message or "")[:1000] or None,
                    row_count=row_count,
                    duration_ms=duration_ms,
                    llm_latency_ms=llm_latency_ms,
                )
                s.add(run)
                s.commit()
                return str(run.id)
        except (SQLAlchemyError, NotFoundError):
            logger.exception("Could not record query run")
            return None

    def list_runs(
        self, status: str | None, q: str | None, page: int, page_size: int
    ) -> Page[QueryRunOut]:
        with self._session() as s:
            stmt = select(QueryRun)
            if status:
                stmt = stmt.where(QueryRun.status == status)
            if q:
                like = f"%{q.lower()}%"
                stmt = stmt.where(
                    func.lower(QueryRun.sql).like(like)
                    | func.lower(func.coalesce(QueryRun.question, "")).like(like)
                )
            total = s.scalar(select(func.count()).select_from(stmt.subquery())) or 0
            rows = s.scalars(
                stmt.order_by(QueryRun.created_at.desc()).offset(page * page_size).limit(page_size)
            ).all()
            items = [_run_out(r) for r in rows]
        return Page(items=items, total=total, page=page, page_size=page_size)

    # ---- saved queries ----
    def list_saved(self) -> list[SavedQueryOut]:
        with self._session() as s:
            rows = s.scalars(select(SavedQuery).order_by(SavedQuery.created_at.desc())).all()
            return [_saved_out(q) for q in rows]

    def create_saved(self, body: SavedQueryIn) -> SavedQueryOut:
        with self._session() as s:
            q = SavedQuery(
                name=body.name, question=body.question, sql=body.sql, chart_spec=body.chart_spec
            )
            s.add(q)
            s.commit()
            return _saved_out(q)

    def rename_saved(self, saved_id: str, name: str) -> SavedQueryOut:
        with self._session() as s:
            q = s.get(SavedQuery, _id(saved_id))
            if q is None:
                raise NotFoundError("Saved query not found")
            q.name = name
            s.commit()
            return _saved_out(q)

    def delete_saved(self, saved_id: str) -> None:
        with self._session() as s:
            q = s.get(SavedQuery, _id(saved_id))
            if q is None:
                raise NotFoundError("Saved query not found")
            s.delete(q)
            s.commit()

    # ---- stats ----
    def stats(self) -> Stats:
        with self._session() as s:
            total = s.scalar(select(func.count()).select_from(QueryRun)) or 0
            ok = (
                s.scalar(
                    select(func.count()).select_from(QueryRun).where(QueryRun.status == "success")
                )
                or 0
            )
            avg_dur = s.scalar(select(func.avg(QueryRun.duration_ms)))
            avg_llm = s.scalar(select(func.avg(QueryRun.llm_latency_ms)))
            convs = s.scalar(select(func.count()).select_from(Conversation)) or 0
            saved = s.scalar(select(func.count()).select_from(SavedQuery)) or 0
            by_provider = s.execute(
                select(QueryRun.provider, func.count())
                .where(QueryRun.provider.is_not(None))
                .group_by(QueryRun.provider)
                .order_by(func.count().desc())
            ).all()
        return Stats(
            total_runs=total,
            success_runs=ok,
            success_rate=round(ok / total, 4) if total else 0.0,
            avg_duration_ms=float(avg_dur) if avg_dur is not None else None,
            avg_llm_latency_ms=float(avg_llm) if avg_llm is not None else None,
            conversations=convs,
            saved_queries=saved,
            by_provider=[ProviderStat(provider=str(p), runs=n) for p, n in by_provider],
        )
