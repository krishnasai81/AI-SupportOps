"""Risk and escalation classification. Escalation is not an approval gate."""
import re

SENSITIVE_PATTERNS = {
    "refund": [r"\brefund\b", r"\bmoney\s+back\b", r"\breverse\s+(?:the\s+)?payment\b"],
    "account_modification": [r"\bchange\s+(?:my\s+)?(?:email|password|phone|username)\b", r"\bupdate\s+(?:my\s+)?account\b"],
    "subscription_modification": [r"\bcancel\s+(?:my\s+)?subscription\b", r"\b(?:upgrade|downgrade|change)\s+(?:my\s+)?plan\b"],
    "security_concern": [r"\bunauthorized\s+access\b", r"\bhacked\b", r"\bsecurity\s+(?:breach|issue|concern|threat)\b", r"\bsuspicious\s+login\b", r"\baccount\s+compromised\b", r"\bphishing\b"],
}


def detect_sensitive_action(text: str) -> str | None:
    lowered = (text or "").lower()
    for action, patterns in SENSITIVE_PATTERNS.items():
        if any(re.search(pattern, lowered) for pattern in patterns):
            return action
    return None


def evaluate_escalation(state: dict) -> tuple[bool, str]:
    reasons = []
    if detect_sensitive_action(f"{state.get('subject', '')} {state.get('description', '')}") == "security_concern":
        reasons.append("Security incident requires specialist handling")
    if str(state.get("priority", "")).lower() == "critical":
        reasons.append("Critical-priority ticket")
    try:
        if float(state.get("classification_confidence", 1.0)) < 0.60:
            reasons.append("Low classification confidence; answer may be limited")
    except (TypeError, ValueError):
        reasons.append("Classification confidence could not be verified")
    return bool(reasons), "; ".join(reasons)


def escalation_agent(state: dict) -> dict:
    needs_escalation, reason = evaluate_escalation(state)
    response = state.get("final_response", "")
    if needs_escalation and not response:
        response = "Your request has been recorded. The available information is limited, so this ticket has been prioritized for specialist support."
    return {
        "needs_escalation": needs_escalation,
        "escalation_reason": reason,
        "final_response": response,
        "current_agent": "escalation_agent",
        "agent_trace": state.get("agent_trace", []) + ["escalation_agent"],
    }
