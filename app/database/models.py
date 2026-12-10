
from datetime import datetime
import enum

from sqlalchemy import (
    Boolean,
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Numeric,
    Enum,
    Index,
    UniqueConstraint,
    JSON,
)
from sqlalchemy.orm import relationship
from sqlalchemy.types import TypeDecorator

from pgvector.sqlalchemy import Vector

from app.database.connection import Base


# ============================================================
# CUSTOM VECTOR TYPE
# PostgreSQL: pgvector
# SQLite: JSON (for local testing)
# ============================================================

class VectorOrJSON(TypeDecorator):

    impl = JSON
    cache_ok = True

    def __init__(self, dimensions=384):
        self.dimensions = dimensions
        super().__init__()

    def load_dialect_impl(self, dialect):

        if dialect.name == "postgresql":
            return dialect.type_descriptor(
                Vector(self.dimensions)
            )

        return dialect.type_descriptor(JSON())


# ============================================================
# ENUMS
# ============================================================

class TicketCategory(str, enum.Enum):
    BILLING = "billing"
    TECHNICAL = "technical"
    ACCOUNT = "account"
    SUBSCRIPTION = "subscription"
    GENERAL = "general"


class TicketPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TicketStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"

# ============================================================
# CUSTOMER MODEL
# ============================================================

class Customer(Base):

    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), nullable=False)

    email = Column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    tickets = relationship(
        "Ticket",
        back_populates="customer"
    )

    messages = relationship(
        "TicketMessage",
        back_populates="customer"
    )

    subscriptions = relationship(
        "Subscription",
        back_populates="customer"
    )

    payments = relationship(
        "Payment",
        back_populates="customer"
    )

    orders = relationship("Order", back_populates="customer")


# ============================================================
# TICKET MODEL
# ============================================================

class Ticket(Base):

    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)

    subject = Column(String(200), nullable=False)

    description = Column(Text, nullable=False)

    normalized_subject = Column(Text, nullable=True)
    normalized_description = Column(Text, nullable=True)
    preferred_language = Column(String(16), nullable=False, default="en")

    category = Column(
        Enum(
            TicketCategory.BILLING,
            TicketCategory.TECHNICAL,
            TicketCategory.ACCOUNT,
            TicketCategory.SUBSCRIPTION,
            TicketCategory.GENERAL,
            name="ticket_category",
            native_enum=False
        ),
        default=TicketCategory.GENERAL,
        nullable=False
    )

    priority = Column(
        Enum(
            TicketPriority.LOW,
            TicketPriority.MEDIUM,
            TicketPriority.HIGH,
            TicketPriority.CRITICAL,
            name="ticket_priority",
            native_enum=False
        ),
        default=TicketPriority.MEDIUM,
        nullable=False
    )

    status = Column(
        Enum(
            TicketStatus.OPEN,
            TicketStatus.IN_PROGRESS,
            TicketStatus.RESOLVED,
            TicketStatus.CLOSED,
            name="ticket_status",
            native_enum=False
        ),
        default=TicketStatus.OPEN,
        nullable=False
    )

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    customer = relationship(
        "Customer",
        back_populates="tickets"
    )

    messages = relationship(
        "TicketMessage",
        back_populates="ticket",
        cascade="all, delete-orphan"
    )


# ============================================================
# TICKET MESSAGE MODEL
# ============================================================

class TicketMessage(Base):

    __tablename__ = "ticket_messages"

    id = Column(Integer, primary_key=True, index=True)

    ticket_id = Column(
        Integer,
        ForeignKey("tickets.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=False
    )

    sender_type = Column(
        String(20),
        nullable=False
    )

    message = Column(Text, nullable=False)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    ticket = relationship(
        "Ticket",
        back_populates="messages"
    )

    customer = relationship(
        "Customer",
        back_populates="messages"
    )


# ============================================================
# SUBSCRIPTION MODEL
# ============================================================

class Subscription(Base):

    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=False,
        index=True
    )

    plan_name = Column(String(100), nullable=False)

    status = Column(String(30), nullable=False)

    start_date = Column(DateTime, nullable=True)

    renewal_date = Column(DateTime, nullable=True)

    monthly_price = Column(
        Numeric(10, 2),
        nullable=False
    )

    currency = Column(
        String(10),
        default="INR"
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    customer = relationship(
        "Customer",
        back_populates="subscriptions"
    )


# ============================================================
# PAYMENT MODEL
# ============================================================

class Payment(Base):

    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=False,
        index=True
    )

    transaction_id = Column(
        String(100),
        unique=True,
        nullable=False
    )

    amount = Column(
        Numeric(10, 2),
        nullable=False
    )

    currency = Column(
        String(10),
        default="INR"
    )

    status = Column(
        String(30),
        nullable=False
    )

    payment_method = Column(
        String(50),
        nullable=True
    )

    payment_date = Column(
        DateTime,
        default=datetime.utcnow
    )

    customer = relationship(
        "Customer",
        back_populates="payments"
    )


# ============================================================
# ORDER MODEL (synthetic CloudDesk commerce records)
# ============================================================
class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    order_number = Column(String(80), unique=True, nullable=False, index=True)
    status = Column(String(30), nullable=False)
    items_summary = Column(Text, nullable=False)
    total_amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(10), default="INR")
    placed_at = Column(DateTime, default=datetime.utcnow)
    customer = relationship("Customer", back_populates="orders")


# ============================================================
# DOCUMENT MODEL
# Stores uploaded document metadata
# ============================================================

class Document(Base):

    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)

    filename = Column(
        String(255),
        nullable=False
    )

    file_type = Column(
        String(20),
        nullable=False
    )

    file_hash = Column(
        String(64),
        unique=True,
        nullable=False,
        index=True
    )

    chunk_count = Column(
        Integer,
        default=0,
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    chunks = relationship(
        "DocumentChunk",
        back_populates="document",
        cascade="all, delete-orphan"
    )


# ============================================================
# DOCUMENT CHUNK MODEL
# Stores text chunks and their embeddings
# ============================================================

class DocumentChunk(Base):

    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)

    document_id = Column(
        Integer,
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    chunk_index = Column(
        Integer,
        nullable=False
    )

    content = Column(
        Text,
        nullable=False
    )

    embedding = Column(
        VectorOrJSON(384),
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    document = relationship(
        "Document",
        back_populates="chunks"
    )

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "chunk_index",
            name="uq_document_chunk"
        ),
    )


# ============================================================
# DATABASE INDEXES
# ============================================================

Index(
    "ix_ticket_messages_ticket_created",
    TicketMessage.ticket_id,
    TicketMessage.created_at
)

Index(
    "ix_payments_customer_date",
    Payment.customer_id,
    Payment.payment_date
)
# ============================================================
# APPLICATION USERS (AUTHENTICATION AND ROLE AUTHORIZATION)
# ============================================================

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="customer", index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True, index=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)



# ============================================================
# ACTION EXECUTION AUDIT LOG (replaces approval queue)
# ============================================================
class ActionExecution(Base):
    __tablename__ = "action_executions"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    actor_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    action_type = Column(String(60), nullable=False, index=True)
    target_type = Column(String(40), nullable=False, default="customer")
    target_id = Column(Integer, nullable=True)
    status = Column(String(30), nullable=False, index=True)
    detail = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


# ============================================================
# WORKFLOW RUN TELEMETRY / RECOVERY RECORDS
# ============================================================
class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    status = Column(String(24), nullable=False, default="running", index=True)
    duration_ms = Column(Integer, nullable=True)
    agent_trace = Column(JSON, nullable=False, default=list)
    error = Column(Text, nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    finished_at = Column(DateTime, nullable=True)
