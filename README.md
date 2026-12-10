# AI SupportOps — CloudDesk Multi-Agent Support Platform

An interview-oriented customer-support operations demo built with FastAPI, SQLAlchemy, LangGraph, React/Vite, JWT authentication and a retrieval-augmented knowledge base. It models a fictional SaaS company named **CloudDesk** and uses synthetic local data; it does not connect to real payment processors or customer systems.

## What is included

- JWT authentication and database-backed RBAC (`customer`, `support`, `admin`). Public registration always creates a customer; only admins provision support users.
- LangGraph workflow: classification → knowledge retrieval → supervisor routing → troubleshooting (when relevant) → response generation → risk/escalation evaluation.
- Document ingestion and hybrid dense/keyword retrieval with reciprocal-rank fusion, a deterministic second-stage reranker, source citations and abstention for the internal knowledge base.
- Read-only database tools for customer-scoped order, payment and subscription lookup.
- Simulated operations for eligible refunds, subscription cancellation/plan changes and explicit email changes. The LLM does not select database records or mutate them.
- Action audit log (`action_executions`) with actor, ticket, target, outcome and timestamp.
- Persistent support context assembled from the customer’s own prior tickets/messages, orders, payments and subscriptions.
- Workflow run telemetry (`workflow_runs`) with status, duration, agent trace and failure details; failed tickets can be reprocessed through the authenticated agent endpoint.
- Ticket messages, multilingual normalization/response localization, and optional Mirage image evidence.
- Tests for authentication, role boundaries, RAG helpers, safety classification and action execution.

## Important behavior

There is **no human-approval queue or approval API**. A supported action executes automatically only when the request is explicit, the authenticated user is authorized for the ticket/customer, and the target record is eligible. Refunds operate only on a successful payment belonging to that ticket's customer; cancellation and plan changes operate only on an active subscription belonging to that customer; plan changes use a fixed synthetic plan catalogue; email updates require an explicit new email address. Unsupported, ambiguous or ineligible requests are not executed. Security incidents are flagged for specialist handling and are never auto-remediated. All outcomes are written to the audit log.

These are local simulations. No real money is transferred, no external account is changed, and no real subscription is cancelled. Do not connect this demo to production customer or payment data.

## Backend setup (Windows PowerShell)

```powershell
cd AI-SupportOps-main
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set at least:

```env
DATABASE_URL=sqlite:///./supportops.db
JWT_SECRET_KEY=replace-with-a-random-secret-of-at-least-32-characters
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

For local development SQLite is the default. For Groq-powered responses, provide a valid API key. The configured Ollama OpenAI-compatible endpoint is also available through `LLM_PROVIDER=ollama` and a locally running Ollama server. Embedding model downloads may be required on first knowledge-base use.

Start the API:

```powershell
uvicorn app.main:app --reload
```

API docs: `http://127.0.0.1:8000/docs`; health: `http://127.0.0.1:8000/health`.

## First support/admin account

Create the first admin from the backend environment:

```powershell
python -m app.create_admin
```

The command prompts for the account credentials. Sign in via the frontend. Admins can provision support users through `POST /api/v1/admin/users/support`.

## Frontend setup

Open a second terminal:

```powershell
cd AI-SupportOps-main/frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Set `VITE_API_BASE_URL=http://127.0.0.1:8000` in `frontend/.env` if needed. Open the Vite URL printed in the terminal (normally `http://localhost:5173`).

## Tests and build checks

Backend:

```powershell
pytest -q
```

Frontend:

```powershell
cd frontend
npm run build
npm run lint
```

Some integrations require external setup: Groq requires a key; Ollama requires the local server/model; Mirage image analysis requires the optional Cactus native runtime and its model cache. Install it separately with `pip install -r requirements-vision.txt` on a supported platform. Core ticket/auth/action tests do not require those external services.

## Main API routes

- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`
- `POST /api/v1/tickets/`, `GET /api/v1/tickets/`, `GET /api/v1/tickets/{id}`
- `POST /api/v1/agents/process-ticket/{id}` — authenticated, ticket-scoped processing
- `GET /api/v1/agents/ticket-actions/{id}` — ticket-scoped action audit history
- `GET /api/v1/agents/workflow-runs/{id}` — staff-only workflow run history and diagnostics
- `GET /api/v1/knowledge/documents`, `POST /api/v1/knowledge/documents`, `POST /api/v1/knowledge/query` (staff permissions enforced)
- `POST /api/v1/vision/tickets/{id}/analyze` (owner or staff)

## Existing database upgrade

Fresh SQLite databases create all current tables automatically. For an existing PostgreSQL database, apply the existing authentication/multilingual/vision migration if it has not already been applied, then run:

```bash
psql "$DATABASE_URL" -f migrations/20261210_action_execution_audit.sql
```

The old `approval_requests` table may remain in an upgraded database for backward-compatible data retention, but the application no longer mounts or calls the approval API and the frontend no longer displays an approval center.

## Security notes

- Never commit `.env`, JWT secrets or API keys.
- Use a unique JWT secret of at least 32 characters in production and set `ENVIRONMENT=production`.
- The browser stores a short-lived bearer token in `sessionStorage`; this is a local portfolio implementation, not a hardened production identity solution.
- Keep demo data synthetic. Use a managed identity provider, secure cookies, rate limiting, monitoring and a formal authorization review before any real deployment.

## Staff sign-in and account provisioning

The public registration flow creates **customer** accounts only. Support and administrator roles are never selectable during public sign-up.

1. Configure the database in the root `.env` and start the backend once so the schema is created.
2. Create the first administrator from the project root:
   ```powershell
   python -m app.create_admin
   ```
3. Open the frontend and choose **Staff** on the sign-in screen. The administrator signs in with the credentials created in step 2.
4. In the administrator workspace, open **Team Management** and create each support agent's email and temporary password.
5. Give the credentials to the support agent privately. They choose **Staff** on the same sign-in screen and log in. The API assigns their role; users cannot choose or self-assign a role.

There is intentionally no public support or administrator sign-up. If the first administrator credentials are lost, provision/recover the account through a controlled database-administration procedure rather than adding a public admin-registration endpoint.

## Camera selection

The ticket image-capture component first requests browser camera permission so device labels can be enumerated. It prefers a device whose label indicates an integrated/built-in laptop camera and avoids labels associated with phone-link or virtual cameras where identifiable. When multiple cameras are detected, the user can select the exact camera from the **Camera device** dropdown. Browser camera access requires `localhost` during local development or HTTPS in deployment, and the user must grant camera permission.
