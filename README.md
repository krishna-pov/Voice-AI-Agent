# Voice AI Agent

An agentic appointment-management system for home appliance repair services. It automates customer confirmation, cancellation, rescheduling, multilingual detail extraction, knowledge-grounded question answering, and technician scheduling using a text-based simulation.

## Overview

The system processes 10 existing visits, three technicians and four waitlisted customers using synthetic data. It separates conversational understanding from operational decisions: language models extract customer intent and answer questions, while deterministic Python logic validates requests and allocates technician slots.

The current MVP simulates calls through a CLI. Live telephony, production APIs and an operator dashboard are proposed extensions, not implemented features.

## Demo Video

[Watch the 3-minute project demonstration](https://drive.google.com/file/d/1mwHo1YOiQ9PDAPacfLb4UoZwoCYYTHQY/view?usp=sharing)

The demonstration covers multilingual customer interactions,
conditional agent routing, RAG-based assistance, human
handoffs, technician scheduling, and database verification.

## Features

- Keypad-style confirmation, cancellation and rescheduling.
- Bounded invalid-input retries and no-answer handling.
- English, Hindi and Hinglish structured extraction using Pydantic.
- Turn-by-turn clarification of missing or ambiguous details.
- Safety escalation, contradictory-intent handling and persistent opt-out.
- FAQ and pricing RAG using local embeddings and FAISS.
- Deterministic scheduling with existing-customer priority and compatible FIFO waitlist allocation.
- PostgreSQL operational persistence and MongoDB conversation and decision records.
- LangGraph conditional routing and LangSmith observability.

## Technology stack

| Component | Technology | Purpose |
|---|---|---|
| Language | Python | Application logic |
| Dependency management | uv | Reproducible environment |
| Orchestration | LangGraph | Customer workflow and conditional routing |
| LLM integration | LangChain, ChatGroq | Prompts and structured extraction |
| Model | openai/gpt-oss-120b via Groq | Multilingual understanding and RAG |
| Validation | Pydantic, Python | Typed outputs and deterministic rules |
| Embeddings | all-MiniLM-L6-v2 | Local semantic embeddings |
| Retrieval | FAISS | In-memory vector search |
| Operational database | PostgreSQL (Neon) | Visits, responses and schedules |
| Document database | MongoDB Atlas | Transcripts and decision logs |
| Observability | LangSmith | Execution traces |

## Architecture

```mermaid
flowchart TD
    A[Load pending visits] --> B[Calling Agent]
    B --> C[Persist call response]
    C --> D{Call outcome}
    D -->|Retry allowed| B
    D -->|Confirm or reschedule| E[Detail Agent]
    D -->|Cancel| F[Finalize interaction]
    D -->|No answer or opt out or retry exhausted| H[Human review or stop contact]
    E --> V{Validate details}
    V -->|Clarify| E
    V -->|Question| R[RAG Agent]
    V -->|Valid or cancelled| F
    V -->|Urgent or unresolved| H
    K[FAQ and pricing] --> I[FAISS index]
    I --> R
    R -->|Resolved and valid| F
    R -->|Unresolved| H
    H --> F
    F --> P[(PostgreSQL)]
    F --> M[(MongoDB)]
    F --> T{All visits processed}
    T -->|No| B
    T -->|Yes| S[Decision Agent]
    S --> Q[Validate and save schedule]
    Q --> P
    Q --> M
```

The clarification loop above is conceptual: clarification is performed inside the Detail Agent node, not as a separate LangGraph edge. The global Decision Agent runs after the customer graph completes for all pending visits.

See [architecture documentation](docs/architecture.md) and [proposed integration design](docs/integration.md).

## Agent responsibilities

### Calling Agent

The Calling Agent uses deterministic rules rather than an LLM because keypad choices have explicit meanings. It accepts `1` (confirm), `2` (cancel), `3` (reschedule), blank input (no answer), and the supported opt-out phrase `Do not call me again`. Invalid input receives one retry; a second invalid response escalates. Every call response is persisted, including unsuccessful attempts. No answer does not automatically cancel a reservation.

### Detail Agent

For confirmed or rescheduling customers, the agent collects appliance problem, nearby landmark and preferred appointment slot. LangChain prompts and a Pydantic output schema convert cumulative customer responses into structured information. The extraction prompt supports English, Hindi and Hinglish and instructs the model not to invent missing information.

| Field | Meaning |
|---|---|
| appliance_problem | Description of the fault in English |
| landmark | Nearby location reference |
| preferred_slot | Explicit supported time, or null |
| language | en, hi, hinglish or unknown |
| intent | confirm, cancel, reschedule, unavailable, do_not_call or unclear |
| urgent | Potential safety hazard |
| ambiguous_slot | Vague time preference |
| customer_question | Additional question, if present |

The model receives previous answers as context. Deterministic validation controls the next action. Urgent cases and opt-outs receive priority; explicit unavailability is escalated; ambiguous time preferences receive clarification before generic unclear-intent handling. At most two clarification attempts are allowed. The model does not allocate technician capacity.

### RAG Agent

The knowledge base contains fictional service policies and pricing, not real commercial quotations.

1. Load Markdown FAQ and pricing files.
2. Split by Markdown headers while retaining section context and metadata.
3. Embed chunks locally with all-MiniLM-L6-v2.
4. Build an in-memory FAISS index.
5. Normalize the customer's question into English for retrieval.
6. Retrieve the top three relevant chunks.
7. Generate a structured response using only retrieved context, in the customer's language.
8. Escalate when the answer is unavailable or the interaction remains unresolved.

A relevant document does not necessarily contain the requested answer. For example, the knowledge base explains that motor replacement requires a separate estimate but does not provide an exact motor price. The agent acknowledges that limitation and requests human review.

### Decision Agent

The global scheduler uses deterministic rules, not LLM-generated allocations. It loads all tomorrow's visits, technicians and eligible waiting-list records from PostgreSQL.

- Initialize occupancy for each technician and supported slot (09:00, 11:00, 14:00, 16:00).
- Retain confirmed visits and release cancelled reservations.
- Reserve unresolved, no-answer and human-review appointments to avoid accidental reassignment.
- Process rescheduling requests before waitlisted customers. Prefer the original technician when available; otherwise select an available alternative. Release the old reservation only after successful allocation.
- If the requested slot is full, retain the original reservation and escalate.
- Process eligible waitlist customers in creation-time order, using waitlist ID as a tie-breaker. Allocate requested slots where available; flexible customers receive the earliest available slot.
- Validate uniqueness of technician/date/slot and persist the schedule transactionally in PostgreSQL.
- Save one-line reasons and allocation details to MongoDB decision logs.

The algorithm is greedy and deterministic. It does not optimize travel routes, technician specialties or appointment swaps. All three mock technicians are assumed interchangeable.

## LangGraph workflow

The customer workflow uses a shared `CustomerState` TypedDict. Nodes return state updates; conditional routing selects the next node based on call status or validated `next_action`. Each customer receives fresh state. The graph handles input, calling, response persistence, detail collection, RAG, cancellation, human handoff, stop-contact and finalization. Global scheduling runs separately because it needs the complete set of customer outcomes.

Human handoff means a recorded review requirement and an appropriate customer-facing message. There is no live operator queue or approval interface in the MVP.

## Database design

### PostgreSQL

PostgreSQL is the source of truth for operational data and schedule allocations.

| Table | Responsibility |
|---|---|
| customers | Identity, contact details and do-not-call flag |
| technicians | Technician records |
| visits | Original bookings, status and requested slot |
| waiting_list | Unallocated requests and preferences |
| call_responses | Individual keypad responses and outcomes |
| final_schedule | Validated technician allocations and reasons |

Original bookings and final allocations are separate to preserve history. Foreign keys maintain relationships; unique technician/date/time constraints prevent duplicate allocations. The final schedule identifies either an existing visit or a waitlist entry. Schedule writes and associated status updates use a PostgreSQL transaction.

### MongoDB

| Collection | Responsibility |
|---|---|
| conversations | Transcript, extracted details, RAG results, flags and interaction outcome |
| decision_logs | Scheduling action, reason, allocation and review requirement |

MongoDB accommodates variable-length conversations and nested extraction data without requiring a fixed relational transcript schema. A conversation document is saved for each completed interaction; decision logs capture both successful and unsuccessful allocation decisions. PostgreSQL and MongoDB writes are separate operations, not a distributed transaction.

## Setup and installation

### Prerequisites

- Python compatible with the project's `pyproject.toml`.
- uv installed and available in the terminal.
- A Groq API key with access to the configured model.
- A PostgreSQL database (for example, Neon).
- A MongoDB deployment (for example, Atlas).
- Optional LangSmith account and API key for tracing.

Clone this repository using its GitHub clone URL, then open a terminal in the repository root.

```bash
uv sync
```

Copy `.env.example` to `.env` in the root directory (PowerShell: `Copy-Item .env.example .env` for a fresh setup), then fill in your credentials:

```dotenv
GROQ_API_KEY=your_groq_key
DATABASE_URL=your_postgresql_connection_string
MONGODB_URI=your_mongodb_connection_string
LANGSMITH_TRACING=true
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_API_KEY=your_langsmith_key
LANGSMITH_PROJECT=voice-ai-agent
```

Use real credentials only in your local environment. Never commit `.env`. Configure database access permissions and network allowlists as appropriate. Set `LANGSMITH_TRACING=false` if tracing is not required. The first RAG initialization may download the embedding model; API access and database connectivity are required for the full workflow.

### Initialize and run

Use dedicated empty development databases, not production databases.

```bash
uv run init_db.py
uv run seed_db.py
uv run main.py
```

Initialize and seed only as needed. The seed script creates synthetic visits for tomorrow in the Asia/Kolkata time zone. Follow the interactive CLI prompts for each customer. After all interactions, the application prints the final schedule, decision logs and summary.

### Repeat a mock run

```bash
uv run reset_db.py
uv run main.py
```

**Warning:** The reset script clears mock call responses, final schedules, conversation documents and decision logs, and resets mock customer and appointment state. Use it only against dedicated development databases. Preserve evidence before resetting. Existing finalized schedules are rejected by the scheduler to avoid accidental duplicate writes.

## Project structure

The repository uses root-level application modules, with separate directories for documentation, test scripts, synthetic examples and the knowledge base. Local credentials, virtual environments and generated caches are excluded from version control.

```text
.
├── main.py                 # CLI entry point and global orchestration
├── workflow.py             # LangGraph customer workflow
├── state.py                # Shared customer state
├── calling_agent.py        # Deterministic keypad handling
├── detail_agent.py         # Multilingual structured extraction
├── validation.py           # Business rules and routing decisions
├── rag_agent.py             # Knowledge retrieval and answer generation
├── decision_agent.py        # Global scheduling logic
├── database.py             # PostgreSQL operations
├── mongo_db.py             # MongoDB operations
├── schema.sql              # Relational schema and constraints
├── init_db.py              # Schema initialization
├── seed_db.py              # Synthetic data
├── reset_db.py             # Development reset
├── knowledge_base/
│   ├── faq.md
│   └── pricing.md
├── dataset/
│   └── customer_examples.jsonl
├── docs/
│   ├── architecture.md
│   ├── integration.md
│   ├── TEST_RESULTS.md
│   └── evidence/
├── tests/
│   ├── test_ambiguous.py
│   └── test_tracing.py
├── .env.example            # Credential-free configuration template
├── .gitignore
├── .python-version
├── pyproject.toml
├── uv.lock
└── README.md
```

## Testing and results

Run the standalone test scripts as modules from the repository root after configuring the environment:

```bash
uv run python -m tests.test_tracing
uv run python -m tests.test_ambiguous
```

The tracing script intentionally exercises a missing-input failure; the ambiguity script is interactive. These commands reflect the reorganized layout and should be verified locally after moving the files.

See [TEST_RESULTS.md](docs/TEST_RESULTS.md) for detailed inputs, outcomes and evidence. The recorded end-to-end run processed all ten customers and generated the following results for 30 December 2026.

| Scenario | Observed result |
|---|---|
| Invalid keypad input | Retry and successful confirmation |
| No answer | Human review; reservation retained |
| Confirmation followed by unavailability | Human review |
| Ambiguous time | Initially escalated without clarification; corrected component retest performed two clarification attempts before escalation |
| Fully booked requested slot | Rejected allocation; original reservation retained |
| Burning smell | Safety warning and immediate escalation |
| Unknown motor replacement price | No invented price; human review |
| Do not call | Persistent opt-out flag verified in PostgreSQL |

Seven scenarios behaved as intended in the original end-to-end run; the ambiguous-time case passed after a validation-priority fix in an independent component retest. A corrected full end-to-end rerun has not been performed.

| Metric | Recorded result |
|---|---:|
| Existing customer interactions | 10 |
| Final appointments | 5 |
| Original confirmed appointments | 2 |
| Waitlist allocations | 3 |
| Waitlist requests retained | 1 |
| Decision logs reported saved | 14 |
| Human review decisions | 7 |
| Unreserved technician slots | 0 |
| Duplicate technician-slot allocations | 0 |

Zero unreserved slots does not mean twelve confirmed appointments: seven slots remain reserved pending human review.

### Recorded final schedule

| Technician | Time | Customer | Appliance |
|---|---|---|---|
| Ramesh | 09:00 | Rahul | AC |
| Ramesh | 16:00 | Sneha | AC |
| Suresh | 09:00 | Arjun | AC |
| Suresh | 16:00 | Aditya | Washing Machine |
| Vikram | 16:00 | Riya | Microwave |

Priya's cancellation freed a slot used by Arjun. Meera remained on the waitlist because her preferred 14:00 slot was unavailable.

## Database verification queries

### Tomorrow's schedule by technician

```sql
SELECT t.name AS technician, f.visit_date, f.time_slot,
       c.name AS customer,
       COALESCE(v.appliance, w.appliance) AS appliance, f.reason
FROM final_schedule f
JOIN technicians t ON f.technician_id = t.technician_id
JOIN customers c ON f.customer_id = c.customer_id
LEFT JOIN visits v ON f.visit_id = v.visit_id
LEFT JOIN waiting_list w ON f.waitlist_id = w.waitlist_id
WHERE f.visit_date = (CURRENT_TIMESTAMP AT TIME ZONE 'Asia/Kolkata')::date + 1
ORDER BY t.technician_id, f.time_slot;
```

For historical evidence, substitute the recorded schedule date instead of the dynamic tomorrow filter.

### Double-booking check

```sql
SELECT technician_id, visit_date, time_slot, COUNT(*) AS booking_count
FROM final_schedule
GROUP BY technician_id, visit_date, time_slot
HAVING COUNT(*) > 1;
```

Expected: no rows.

### Persistent opt-out

```sql
SELECT customer_id, name, do_not_call
FROM customers WHERE do_not_call = TRUE;
```

### MongoDB filters

In Atlas Data Explorer, select the relevant collection and use these filters:

```json
{"customer_id": 1}
```

Use `conversations` to inspect Rahul's transcript and extracted details.

```json
{"requires_human": true}
```

Use `decision_logs` to retrieve human review decisions, including scheduling-level escalations.

```json
{"customer_id": 8}
```

Use `conversations` to inspect the unknown-pricing RAG result. The observed document records `answer_found: false`, `question_answered: false`, and `requires_human: true`.

## LangSmith observability

Tracing is configured through environment variables. Customer graph runs carry customer and visit metadata; the global Decision Agent is separately traced. The successful extraction trace demonstrates prompt, model and structured parsing execution. The controlled failure trace omits a required prompt variable and demonstrates a prompt-stage error before model invocation. This is an execution-failure example, not a customer business-rule rejection.

Supporting screenshots and execution logs are maintained in `docs/evidence/`.

## Multilingual examples

[`dataset/customer_examples.jsonl`](dataset/customer_examples.jsonl) contains ten synthetic input/expected-output examples for structured extraction. They are manually authored examples, not measured model predictions or evidence of fine-tuning. No model training is performed.

## Production integration and limitations

The proposed integration uses authenticated APIs and telephony webhooks to connect an existing booking platform to the agent, with human review and schedule-update notifications. See [integration design](docs/integration.md).

Current limitations:

- Text simulation only; no live calls, speech recognition or speech synthesis.
- Synchronous processing and no durable workflow checkpointing.
- LLM extraction can misclassify ambiguous intent; bounded clarification and validation reduce but do not eliminate this risk.
- RAG answers are constrained by a small fictional knowledge base; retrieval and generation are not guaranteed to be correct.
- Human handoffs are persisted flags and messages, not completed operator actions.
- Waitlist allocation assumes prior consent and interchangeable technicians; no travel or skills optimization.
- Cross-database writes are not atomic; production deployment needs reconciliation, idempotency and retry handling.
- The scheduler is intended for a single mock campaign, not concurrent production workers.
- Opt-out recognition at the keypad stage is limited to the supported phrase; production systems need broader recognition and consent controls.
- Detail extraction runtime failures require more robust recovery in production.

Future improvements include real telephony, authenticated FastAPI endpoints, durable queues, human review tooling, availability synchronization, broader multilingual evaluation, and automated regression tests.

## Author

Krishna Rathore — NIT Rourkela

Built as an AI/ML internship assignment and portfolio project using synthetic data.
