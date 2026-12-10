import time
from datetime import datetime

from sqlalchemy.orm import Session

from app.database.models import (
    Ticket, TicketMessage, User, TicketCategory, TicketPriority,
    TicketStatus, WorkflowRun,
)
from app.workflow.graph import build_support_graph
from app.services.translation_service import localize_response
from app.services.action_executor import execute_requested_action
from app.tools.database_tools import build_customer_business_context


async def process_ticket(db: Session, ticket_id: int, actor: User) -> dict | None:
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        return None
    if actor.role == "customer" and actor.customer_id != ticket.customer_id:
        raise PermissionError("You cannot process another customer's ticket.")

    run = WorkflowRun(ticket_id=ticket.id, actor_user_id=actor.id, status="running", agent_trace=[])
    db.add(run)
    db.commit()
    db.refresh(run)
    run_id = run.id
    started = time.perf_counter()

    try:
        subject = ticket.normalized_subject or ticket.subject
        description = ticket.normalized_description or ticket.description
        visual_messages = (
            db.query(TicketMessage)
            .filter(TicketMessage.ticket_id == ticket.id,
                    TicketMessage.message.like("Visual evidence (Mirage):%"))
            .order_by(TicketMessage.created_at.asc()).all()
        )
        visual_evidence = [m.message for m in visual_messages]
        if visual_evidence:
            description += "\n\nVisual evidence from customer-provided image(s):\n" + "\n".join(visual_evidence)

        business_context = build_customer_business_context(db, ticket.customer_id)
        initial_state = {
            "ticket_id": ticket.id, "customer_id": ticket.customer_id,
            "customer_email": ticket.customer.email, "subject": subject,
            "description": description, "business_context": business_context,
            "category": "general", "priority": "medium",
            "classification_confidence": 0.0, "supervisor_decision": "",
            "knowledge_context": [], "knowledge_found": False,
            "troubleshooting_steps": [], "draft_response": "", "final_response": "",
            "needs_escalation": False, "escalation_reason": "",
            "current_agent": "", "agent_trace": [], "error": "",
        }
        result = await build_support_graph(db).ainvoke(initial_state)
        ticket.category = TicketCategory(result["category"])
        ticket.priority = TicketPriority(result["priority"])
        ticket.status = TicketStatus.IN_PROGRESS

        action_result = execute_requested_action(db, ticket, actor)
        response_text = result["final_response"]
        if action_result:
            if action_result["status"] == "executed":
                response_text += "\n\nAction result: " + action_result["detail"]
            elif action_result["status"] == "not_executed":
                response_text += "\n\nAction status: " + action_result["detail"]
            else:
                response_text += "\n\n" + action_result["detail"]

        customer_response = await localize_response(response_text, ticket.preferred_language or "en")
        db.add(TicketMessage(ticket_id=ticket.id, customer_id=ticket.customer_id,
                             sender_type="agent", message=customer_response))
        if action_result and action_result["status"] == "executed":
            ticket.status = TicketStatus.RESOLVED
        elif result.get("needs_escalation"):
            ticket.status = TicketStatus.IN_PROGRESS

        run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
        run.status = "completed"
        run.duration_ms = int((time.perf_counter() - started) * 1000)
        run.agent_trace = result.get("agent_trace", [])
        run.finished_at = datetime.utcnow()
        db.commit()
        db.refresh(ticket)
    except Exception as exc:
        db.rollback()
        failed_run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
        if failed_run:
            failed_run.status = "failed"
            failed_run.duration_ms = int((time.perf_counter() - started) * 1000)
            failed_run.error = f"{type(exc).__name__}: {str(exc)}"[:2000]
            failed_run.finished_at = datetime.utcnow()
            db.commit()
        raise

    return {
        "ticket_id": ticket.id, "workflow_run_id": run_id,
        "category": result["category"], "priority": result["priority"],
        "classification_confidence": result["classification_confidence"],
        "supervisor_decision": result["supervisor_decision"],
        "knowledge_found": result["knowledge_found"],
        "knowledge_context": result.get("knowledge_context", []),
        "troubleshooting_steps": result["troubleshooting_steps"],
        "response": customer_response,
        "needs_escalation": result.get("needs_escalation", False),
        "escalation_reason": result.get("escalation_reason", ""),
        "action_execution": action_result,
        "status": ticket.status, "agent_trace": result["agent_trace"],
        "visual_evidence_count": len(visual_evidence),
        "language": ticket.preferred_language or "en",
    }
