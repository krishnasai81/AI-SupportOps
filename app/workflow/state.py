from typing import TypedDict


class SupportState(TypedDict, total=False):
    ticket_id: int
    customer_id: int
    customer_email: str
    subject: str
    description: str
    business_context: str
    category: str
    priority: str
    classification_confidence: float
    supervisor_decision: str
    knowledge_context: list[dict]
    knowledge_found: bool
    troubleshooting_steps: list[str]
    draft_response: str
    final_response: str
    needs_escalation: bool
    escalation_reason: str
    current_agent: str
    agent_trace: list[str]
    error: str
