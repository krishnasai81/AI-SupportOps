"""Read-only database tools scoped to a single CloudDesk customer."""
from sqlalchemy.orm import Session
from app.database.models import Customer, Ticket, TicketMessage, Payment, Subscription, Order


def find_customer_by_email(db: Session, email: str):
    return db.query(Customer).filter(Customer.email == email.lower().strip()).first()


def get_customer_tickets(db: Session, customer_id: int):
    return db.query(Ticket).filter(Ticket.customer_id == customer_id).order_by(Ticket.created_at.desc()).all()


def get_customer_payments(db: Session, customer_id: int):
    return db.query(Payment).filter(Payment.customer_id == customer_id).order_by(Payment.payment_date.desc()).all()


def get_payment_by_transaction(db: Session, transaction_id: str):
    return db.query(Payment).filter(Payment.transaction_id == transaction_id).first()


def get_customer_subscriptions(db: Session, customer_id: int):
    return db.query(Subscription).filter(Subscription.customer_id == customer_id).all()


def get_customer_by_id(db: Session, customer_id: int):
    return db.query(Customer).filter(Customer.id == customer_id).first()


def get_customer_orders(db: Session, customer_id: int):
    return db.query(Order).filter(Order.customer_id == customer_id).order_by(Order.placed_at.desc()).all()


def build_customer_business_context(db: Session, customer_id: int) -> str:
    """Build a compact verified snapshot; never query outside customer scope."""
    orders = get_customer_orders(db, customer_id)[:5]
    payments = get_customer_payments(db, customer_id)[:5]
    subscriptions = get_customer_subscriptions(db, customer_id)
    recent_tickets = (db.query(Ticket).filter(Ticket.customer_id == customer_id)
                      .order_by(Ticket.updated_at.desc()).limit(3).all())
    lines = ["Verified CloudDesk account records and persistent support history (read-only):"]
    lines.extend([f"Order {o.order_number}: {o.status}; {o.items_summary}; {o.currency} {o.total_amount}; placed {o.placed_at}" for o in orders])
    lines.extend([f"Payment {p.transaction_id}: {p.status}; {p.currency} {p.amount}; date {p.payment_date}" for p in payments])
    lines.extend([f"Subscription {s.plan_name}: {s.status}; {s.currency} {s.monthly_price}/month; renewal {s.renewal_date}" for s in subscriptions])
    for ticket in recent_tickets:
        last_messages = (db.query(TicketMessage).filter(TicketMessage.ticket_id == ticket.id)
                         .order_by(TicketMessage.created_at.desc()).limit(2).all())
        lines.append(f"Prior ticket #{ticket.id}: {ticket.subject}; status={ticket.status}; category={ticket.category}.")
        for message in reversed(last_messages):
            lines.append(f"Prior {message.sender_type} message: {message.message[:500]}")
    if len(lines) == 1:
        lines.append("No order, payment or subscription records were found.")
    return "\n".join(lines)
