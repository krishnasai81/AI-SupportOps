"""Deterministic, auditable execution of supported CloudDesk demo actions.

The LLM never chooses the target record or directly mutates data. This module
parses a narrow set of explicit requests and enforces ownership and state rules.
"""
import re
from datetime import datetime
from decimal import Decimal
from sqlalchemy.orm import Session

from app.database.models import ActionExecution, Customer, Payment, Subscription, User


def _record(db: Session, *, ticket_id: int, customer_id: int, actor: User,
            action: str, status: str, detail: str, target_type: str = "customer",
            target_id: int | None = None) -> dict:
    row = ActionExecution(
        ticket_id=ticket_id, customer_id=customer_id, actor_user_id=actor.id,
        action_type=action, target_type=target_type, target_id=target_id,
        status=status, detail=detail[:2000], created_at=datetime.utcnow(),
    )
    db.add(row)
    db.flush()
    return {"id": row.id, "action": action, "status": status, "detail": detail}


def execute_requested_action(db: Session, ticket, actor: User) -> dict | None:
    """Execute only unambiguous, explicitly requested supported demo actions."""
    text = f"{ticket.subject or ''}\n{ticket.normalized_description or ticket.description or ''}"
    lowered = text.lower()
    customer = db.query(Customer).filter(Customer.id == ticket.customer_id).first()
    if customer is None:
        return None

    # Security incidents are never auto-remediated by text inference.
    if re.search(r"\b(hacked|phishing|unauthorized access|account compromised|data breach)\b", lowered):
        return _record(db, ticket_id=ticket.id, customer_id=customer.id, actor=actor,
                       action="security_incident", status="escalated",
                       detail="Security concern detected. No account changes were made; the ticket was prioritized for specialist handling.")

    # Refund: choose the transaction only when the user provides its ID; otherwise
    # the latest successful payment is eligible. Refunds are simulated in this DB.
    if re.search(r"\b(refund|money back|reverse (?:the )?payment)\b", lowered):
        tx_match = re.search(r"\b(?:transaction|payment|txn)(?:\s+id)?\s*[:#-]?\s*([A-Za-z0-9_-]{4,})\b", text, re.I)
        query = db.query(Payment).filter(Payment.customer_id == customer.id)
        if tx_match:
            query = query.filter(Payment.transaction_id == tx_match.group(1))
        else:
            query = query.filter(Payment.status.in_(["success", "successful", "paid", "completed"]))
        eligible_payments = query.order_by(Payment.payment_date.desc()).all()
        if not tx_match and len(eligible_payments) > 1:
            return _record(db, ticket_id=ticket.id, customer_id=customer.id, actor=actor,
                           action="refund", status="not_executed",
                           detail="Multiple successful payments were found. Specify the transaction ID so the correct payment can be selected.")
        payment = eligible_payments[0] if eligible_payments else None
        if payment is None:
            return _record(db, ticket_id=ticket.id, customer_id=customer.id, actor=actor,
                           action="refund", status="not_executed", detail="No matching payment record was found.")
        if str(payment.status).lower() not in {"success", "successful", "paid", "completed"}:
            return _record(db, ticket_id=ticket.id, customer_id=customer.id, actor=actor,
                           action="refund", status="not_executed", detail=f"Payment {payment.transaction_id} is not in a refundable state ({payment.status}).",
                           target_type="payment", target_id=payment.id)
        payment.status = "refunded"
        result = _record(db, ticket_id=ticket.id, customer_id=customer.id, actor=actor,
                         action="refund", status="executed",
                         detail=f"Simulated refund of {payment.currency} {Decimal(payment.amount):.2f} for transaction {payment.transaction_id}.",
                         target_type="payment", target_id=payment.id)
        return result

    # Subscription cancellation applies only to one active subscription.
    if re.search(r"\b(cancel|terminate) (?:my |the )?subscription\b", lowered):
        sub = db.query(Subscription).filter(
            Subscription.customer_id == customer.id,
            Subscription.status.in_(["active", "trialing"]),
        ).order_by(Subscription.created_at.desc()).first()
        if sub is None:
            return _record(db, ticket_id=ticket.id, customer_id=customer.id, actor=actor,
                           action="cancel_subscription", status="not_executed", detail="No active subscription was found.")
        sub.status = "cancelled"
        return _record(db, ticket_id=ticket.id, customer_id=customer.id, actor=actor,
                       action="cancel_subscription", status="executed",
                       detail=f"Simulated cancellation of {sub.plan_name} subscription.",
                       target_type="subscription", target_id=sub.id)


    # Plan changes are constrained to a small synthetic catalogue.
    plan_match = re.search(r"\b(?:upgrade|downgrade|change) (?:my )?(?:subscription )?plan to (Basic|Pro|Business|Enterprise)\b", text, re.I)
    if plan_match:
        catalogue = {"basic": Decimal("499.00"), "pro": Decimal("999.00"),
                     "business": Decimal("2499.00"), "enterprise": Decimal("4999.00")}
        sub = db.query(Subscription).filter(
            Subscription.customer_id == customer.id, Subscription.status == "active"
        ).order_by(Subscription.created_at.desc()).first()
        if sub is None:
            return _record(db, ticket_id=ticket.id, customer_id=customer.id, actor=actor,
                           action="change_plan", status="not_executed", detail="No active subscription was found.")
        new_plan = plan_match.group(1).title()
        old_plan = sub.plan_name
        sub.plan_name = new_plan
        sub.monthly_price = catalogue[new_plan.lower()]
        return _record(db, ticket_id=ticket.id, customer_id=customer.id, actor=actor,
                       action="change_plan", status="executed",
                       detail=f"Simulated plan change from {old_plan} to {new_plan} at INR {sub.monthly_price}/month.",
                       target_type="subscription", target_id=sub.id)

    # Email changes require a concrete address and update both profile and login.
    email_match = re.search(r"\b(?:change|update) (?:my )?(?:account )?email(?: address)? to ([A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,})\b", text, re.I)
    if email_match:
        new_email = email_match.group(1).lower()
        if actor.role == "customer" and actor.customer_id != customer.id:
            raise PermissionError("You cannot modify another customer's account.")
        if db.query(Customer).filter(Customer.email == new_email, Customer.id != customer.id).first() or db.query(User).filter(User.email == new_email, User.id != actor.id).first():
            return _record(db, ticket_id=ticket.id, customer_id=customer.id, actor=actor,
                           action="change_email", status="not_executed", detail="The requested email address is already in use.")
        customer.email = new_email
        linked_user = db.query(User).filter(User.customer_id == customer.id).first()
        if linked_user:
            linked_user.email = new_email
        return _record(db, ticket_id=ticket.id, customer_id=customer.id, actor=actor,
                       action="change_email", status="executed", detail=f"Customer email updated to {new_email}.",
                       target_type="customer", target_id=customer.id)
    return None
