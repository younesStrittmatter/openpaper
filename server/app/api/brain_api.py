import logging
import uuid
from typing import Any, cast

from app.auth.dependencies import get_required_user
from app.database.crud.highlight_crud import highlight_crud
from app.database.database import get_db
from app.database.models import Paper, RoleType
from app.openpaper_brain.env import obsidian_brain_from_env
from app.openpaper_coworker.backend import CoworkerMessage
from app.openpaper_coworker.claude import ClaudeCoworker
from app.openpaper_sync import citation, learn
from app.schemas.user import CurrentUser
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

brain_router = APIRouter()


class AskCoworkerBody(BaseModel):
    messages: list[dict[str, Any]] = Field(default_factory=list)
    stream: bool = False


@brain_router.post("/ask-coworker")
async def ask_coworker(
    body: AskCoworkerBody,
    current_user: CurrentUser = Depends(get_required_user),
):
    """Run a short coworker chat for a mark or note."""

    _ = current_user
    msgs: list[dict[str, Any]] = []
    for m in body.messages:
        raw = m.get("content", "")
        text = raw if isinstance(raw, str) else str(raw)
        msgs.append({"role": str(m.get("role", "user")), "content": text})
    coworker = ClaudeCoworker()
    typed_msgs = cast(list[CoworkerMessage], msgs)
    if body.stream:

        async def gen() -> Any:
            async for chunk in coworker.stream(typed_msgs):
                yield chunk

        return StreamingResponse(gen(), media_type="text/plain; charset=utf-8")

    text = coworker.chat(typed_msgs)
    return JSONResponse({"text": text})


class CheckCitationBody(BaseModel):
    reference: str
    claimed_title: str | None = None
    claimed_year: int | None = None
    claimed_authors: list[str] | None = None


@brain_router.post("/check-citation")
async def check_citation(
    body: CheckCitationBody,
    current_user: CurrentUser = Depends(get_required_user),
):
    _ = current_user
    result = citation.check(
        body.reference,
        claimed_title=body.claimed_title,
        claimed_year=body.claimed_year,
        claimed_authors=body.claimed_authors,
    )
    return JSONResponse(
        {
            "level": result.level,
            "confidence": result.confidence,
            "source": result.source,
            "metadata": result.metadata,
        }
    )


class DistillBody(BaseModel):
    paper_id: str
    confirm: bool = False


@brain_router.post("/distill")
async def distill_into_brain(
    body: DistillBody,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_required_user),
):
    brain = obsidian_brain_from_env()
    if brain is None:
        raise HTTPException(status_code=503, detail="Brain vault is not configured")

    try:
        try:
            pid = uuid.UUID(body.paper_id)
        except ValueError as e:
            raise HTTPException(status_code=400, detail="Invalid paper_id") from e

        paper = db.query(Paper).filter(Paper.id == pid).first()
        if not paper or paper.user_id != current_user.id:
            raise HTTPException(status_code=404, detail="Paper not found")

        highlights = highlight_crud.get_highlights_by_paper_id(
            db, paper_id=str(pid), user=current_user
        )
        lines: list[str] = []
        for h in highlights:
            if h.role != RoleType.USER.value:
                continue
            lines.append(f"- p{h.page_number}: {h.raw_text}")
        excerpt = "\n".join(lines) or "(no user highlights yet)"
        doc_label = paper.title or str(paper.id)
        coworker = ClaudeCoworker()
        bullets = learn.distill_patterns(
            coworker, marks_excerpt=excerpt, doc_label=doc_label
        )
        if body.confirm:
            learn.append_learned(brain, doc_label=doc_label, bullets_markdown=bullets)
        return JSONResponse({"bullets": bullets, "saved": body.confirm})
    finally:
        brain.close()
