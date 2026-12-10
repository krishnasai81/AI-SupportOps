import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import Ticket, ActionExecution, WorkflowRun
from app.security import get_current_user, require_ticket_access, require_roles
from app.services.agent_service import process_ticket

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/agents", tags=["AI Agent System"])


@router.post("/process-ticket/{ticket_id}")
async def process_support_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    require_ticket_access(ticket, user)
    try:
        result = await process_ticket(db=db, ticket_id=ticket_id, actor=user)
        if result is None:
            raise HTTPException(status_code=404, detail="Ticket not found.")
        return {"message": "Ticket processed successfully.", "result": result}
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Agent workflow failed for ticket %s", ticket_id)
        raise HTTPException(status_code=500, detail="Agent workflow failed. Check server logs.") from exc


@router.get("/ticket-actions/{ticket_id}")
def get_ticket_action_history(
    ticket_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    require_ticket_access(ticket, user)
    rows = (db.query(ActionExecution)
            .filter(ActionExecution.ticket_id == ticket_id)
            .order_by(ActionExecution.created_at.desc()).all())
    return [{"id": row.id, "action": row.action_type, "status": row.status,
             "target_type": row.target_type, "target_id": row.target_id,
             "detail": row.detail, "created_at": row.created_at}
            for row in rows]


@router.get("/workflow-runs/{ticket_id}")
def get_workflow_runs(
    ticket_id: int,
    db: Session = Depends(get_db),
    user=Depends(require_roles("support", "admin")),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    rows = (db.query(WorkflowRun).filter(WorkflowRun.ticket_id == ticket_id)
            .order_by(WorkflowRun.started_at.desc()).limit(20).all())
    return [{"id": row.id, "status": row.status, "duration_ms": row.duration_ms,
             "agent_trace": row.agent_trace, "error": row.error,
             "started_at": row.started_at, "finished_at": row.finished_at}
            for row in rows]
