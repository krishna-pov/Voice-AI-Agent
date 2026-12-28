# Voice AI Agent — Architecture

```mermaid
flowchart TD
    A[Mock Customer Visits - PostgreSQL] --> B[Calling Agent]
    B --> C{Customer Response}
    C -->|Invalid input| D{Retry limit reached?}
    D -->|No| B
    D -->|Yes| H[Human Handoff]
    C -->|No answer| H
    C -->|Cancel| E[Cancellation]
    C -->|Do not call| F[Stop Contact]
    C -->|Confirm or Reschedule| G[Detail Agent]

    G --> V{Validate Extracted Details}
    V -->|Clarification needed| G
    V -->|Urgent or unresolved| H
    V -->|Cancel| E
    V -->|Opt out| F
    V -->|Customer question| R[RAG Agent]
    V -->|Valid details| P[Finalize Interaction]

    K[FAQ and Pricing Knowledge Base] --> I[FAISS Vector Index]
    I --> R
    R -->|Unknown answer| H
    R -->|Answered and validated| P

    E --> P
    F --> P
    H --> P

    P --> PG[(PostgreSQL)]
    P --> M[(MongoDB)]

    P --> T{All customers processed?}
    T -->|No| B
    T -->|Yes| S[Decision Agent]

    S --> S1[Retain confirmed visits]
    S1 --> S2[Process rescheduling]
    S2 --> S3[Allocate waitlist]
    S3 --> S4[Validate no double booking]
    S4 --> FS[(PostgreSQL Final Schedule)]
    S4 --> DL[(MongoDB Decision Logs)]

    LS[LangSmith Tracing] -.-> G
    LS -.-> R
    LS -.-> S
```

## Architecture Notes

- LangGraph orchestrates customer interactions and conditional routing.
- LangChain and Groq handle multilingual structured extraction and RAG.
- FAISS retrieves relevant FAQ and pricing information.
- PostgreSQL stores operational records and scheduling data.
- MongoDB stores transcripts, extracted details and decision logs.
- The deterministic Decision Agent runs after all customer interactions.
- LangSmith provides execution observability.
- Human handoffs are recorded for review.
- Customer calls are simulated through a text-based CLI.
```
