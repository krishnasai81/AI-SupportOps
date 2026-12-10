# AI SupportOps v3 — audited automatic action execution

This version evolves the existing CloudDesk customer-support application. It does not rebuild the project from scratch.

## Removed workflow

- Removed the Approval Center from the React navigation and UI.
- Removed the approval API router and approval service from the running application.
- The application no longer creates approval requests or returns `needs_human_review` / `approval_id` workflow fields.
- Existing `approval_requests` records/tables are left untouched for backward-compatible data retention; they are not read or written by the new runtime.

## Action execution model

The LLM produces a customer-facing explanation only. Deterministic Python code handles the limited supported demo actions:

- Refund a successful payment belonging to the ticket's customer.
- Cancel an active/trialing subscription belonging to the ticket's customer.
- Change an account email only when a concrete new email address is stated.
- Security incidents are flagged for specialist handling and are not automatically remediated.

Every attempt writes an `action_executions` audit row with actor identity, ticket, target, outcome, details and timestamp. Ambiguous, missing, duplicate/ineligible or unsupported operations are not executed. Customer role authorization is enforced against the ticket owner; support/admin may process tickets according to their authenticated role. No browser-supplied role is trusted.

All operations are simulated against local synthetic CloudDesk records. They do not call payment processors or external customer systems.

## New database migration

For existing PostgreSQL deployments, apply `migrations/20261210_action_execution_audit.sql` after the existing auth/multilingual migration where required. Fresh databases create the table using SQLAlchemy metadata.

## Retrieval, memory and observability

- Hybrid dense/keyword retrieval continues to use reciprocal-rank fusion and now uses a lightweight deterministic reranking pass over a larger candidate pool.
- Retrieved knowledge is cited with stable `[Source N]` markers; the response prompt is instructed to abstain when supplied sources do not support a claim.
- The agent workflow receives customer-scoped recent ticket/message history plus order, payment and subscription snapshots as persistent context.
- Workflow runs are persisted with status, duration, agent trace and bounded error detail. Failed runs can be inspected by staff and the ticket can be reprocessed through the authenticated workflow endpoint.

## Test coverage

Added tests for successful/failed payment refund behavior, customer-scoped subscription cancellation, security incident non-remediation and action audit persistence. Existing tests were updated to assert escalation rather than human approval.
