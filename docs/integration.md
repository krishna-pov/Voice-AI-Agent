# Integration Design — Voice AI Agent

## Objective

Integrate the Voice AI Agent with an existing home appliance repair booking platform to automate appointment confirmations, cancellations, rescheduling, customer information collection and technician scheduling.

## Integration Architecture

```mermaid
flowchart LR
    A[Existing Booking Platform] --> B[Integration API]
    B --> C[Voice AI Agent]
    C <--> D[Telephony Provider]
    C --> E[(PostgreSQL)]
    C --> F[(MongoDB)]
    C --> G[Human Review Queue]
    C --> H[Schedule Update Webhook]
    H --> A
```

## Proposed APIs and Webhooks

| Endpoint | Purpose |
|---|---|
| POST /campaigns | Initiate appointment confirmation campaign |
| GET /visits | Retrieve upcoming appointments |
| POST /webhooks/call-response | Receive keypad responses and transcripts |
| GET /technicians/availability | Retrieve technician availability |
| POST /schedules | Submit validated final schedule |
| POST /webhooks/schedule-updated | Notify booking platform of changes |
| POST /handoffs | Create human review requests |

## Database Integration

**PostgreSQL:** Customers, technicians, visits, waiting list, call responses and final schedule. Relational constraints and transactions protect scheduling consistency and prevent double booking.

**MongoDB:** Conversation transcripts, extracted customer details, RAG responses and decision logs. Flexible documents support variable conversation structures and auditing.

Existing platform identifiers should be mapped to internal customer and appointment identifiers.

## Failure Handling

- **No answer or invalid input:** Apply bounded retries where appropriate and escalate unresolved interactions.
- **LLM or API failure:** Retry transient failures and route unresolved cases to human review.
- **Unavailable appointment slot:** Preserve the original reservation until an alternative is confirmed.
- **Database failure:** Roll back incomplete scheduling transactions and retry safely.
- **Duplicate webhook:** Use event identifiers and idempotency checks.
- **Unknown information or safety hazard:** Escalate to a human representative.
- **Opt-out:** Persist the do-not-call preference and exclude the customer from future campaigns.

## Security and Reliability

Use authenticated APIs, HTTPS, verified webhook signatures, restricted database permissions and environment-based secret management. Apply appropriate customer consent and data retention policies.

## Implementation Scope

The current MVP uses simulated text-based calls, LangGraph orchestration, PostgreSQL, MongoDB and deterministic scheduling. Live telephony, production APIs, webhook delivery, durable retry queues and operator dashboards are proposed integration components, not implemented features.