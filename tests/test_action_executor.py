from datetime import datetime
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.connection import Base
from app.database.models import ActionExecution, Customer, Payment, Subscription, Ticket, User
from app.security import hash_password
from app.services.action_executor import execute_requested_action


def make_db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def setup_records(db, description):
    customer = Customer(name="Demo User", email="demo@clouddesk.test")
    db.add(customer); db.flush()
    user = User(email=customer.email, password_hash=hash_password("A-strong-demo-password"), role="customer", customer_id=customer.id, is_active=True)
    ticket = Ticket(subject="Customer request", description=description, customer_id=customer.id)
    db.add_all([user, ticket]); db.flush()
    return customer, user, ticket


def test_refund_executes_only_successful_payment_and_audits():
    db = make_db()
    customer, user, ticket = setup_records(db, "Please refund my payment")
    payment = Payment(customer_id=customer.id, transaction_id="TXN-1001", amount=Decimal("499.00"), currency="INR", status="success", payment_method="card", payment_date=datetime.utcnow())
    db.add(payment); db.commit()
    result = execute_requested_action(db, ticket, user)
    db.commit()
    assert result["status"] == "executed"
    assert payment.status == "refunded"
    assert db.query(ActionExecution).count() == 1
    db.close()


def test_refund_does_not_execute_failed_payment():
    db = make_db()
    customer, user, ticket = setup_records(db, "Please refund my payment")
    payment = Payment(customer_id=customer.id, transaction_id="TXN-1002", amount=Decimal("100.00"), currency="INR", status="failed", payment_method="card", payment_date=datetime.utcnow())
    db.add(payment); db.commit()
    result = execute_requested_action(db, ticket, user)
    db.commit()
    assert result["status"] == "not_executed"
    assert payment.status == "failed"
    db.close()


def test_subscription_cancellation_is_scoped_to_customer():
    db = make_db()
    customer, user, ticket = setup_records(db, "Please cancel my subscription")
    sub = Subscription(customer_id=customer.id, plan_name="Pro", status="active", monthly_price=Decimal("999.00"), currency="INR")
    db.add(sub); db.commit()
    result = execute_requested_action(db, ticket, user)
    db.commit()
    assert result["status"] == "executed"
    assert sub.status == "cancelled"
    db.close()


def test_security_incident_is_never_auto_remediated():
    db = make_db()
    customer, user, ticket = setup_records(db, "My account was hacked")
    result = execute_requested_action(db, ticket, user)
    db.commit()
    assert result["status"] == "escalated"
    assert db.query(Payment).count() == 0
    db.close()


def test_refund_requires_transaction_when_multiple_successful_payments_exist():
    db = make_db()
    customer, user, ticket = setup_records(db, "Please refund my payment")
    for tx in ("TXN-2001", "TXN-2002"):
        db.add(Payment(customer_id=customer.id, transaction_id=tx, amount=Decimal("100.00"), currency="INR", status="success", payment_method="card", payment_date=datetime.utcnow()))
    db.commit()
    result = execute_requested_action(db, ticket, user)
    db.commit()
    assert result["status"] == "not_executed"
    assert "transaction ID" in result["detail"]
    assert all(p.status == "success" for p in db.query(Payment).all())
    db.close()


def test_plan_change_uses_fixed_catalogue():
    db = make_db()
    customer, user, ticket = setup_records(db, "Please change my plan to Pro")
    sub = Subscription(customer_id=customer.id, plan_name="Basic", status="active", monthly_price=Decimal("499.00"), currency="INR")
    db.add(sub); db.commit()
    result = execute_requested_action(db, ticket, user)
    db.commit()
    assert result["status"] == "executed"
    assert sub.plan_name == "Pro"
    assert sub.monthly_price == Decimal("999.00")
    db.close()


def test_customer_business_context_contains_only_requested_customer_records():
    from app.database.models import Order
    from app.tools.database_tools import build_customer_business_context
    db = make_db()
    first, user, ticket = setup_records(db, "Where is my order?")
    second = Customer(name="Other User", email="other@clouddesk.test")
    db.add(second); db.flush()
    db.add_all([
        Order(customer_id=first.id, order_number="ORD-OWN", status="shipped", items_summary="Pro subscription", total_amount=Decimal("999.00")),
        Order(customer_id=second.id, order_number="ORD-OTHER", status="delivered", items_summary="Private item", total_amount=Decimal("10.00")),
    ])
    db.commit()
    context = build_customer_business_context(db, first.id)
    assert "ORD-OWN" in context
    assert "ORD-OTHER" not in context
    db.close()
