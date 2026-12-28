# Test Results — AI Voice Agent

## 1. Test environment

- Execution date: 29 December 2026 (IST)
- Target schedule: 30 December 2026
- Text-based call simulation using mock data: 10 existing visits, 3 technicians, 4 waitlisted customers.
- Stack: Python, LangGraph, LangChain, Groq, PostgreSQL, MongoDB, FAISS and LangSmith.
- Method: manual end-to-end execution followed by a targeted component retest.

## 2. Mandatory test cases

| ID | Scenario / input | Expected behavior | Observed behavior | Result |
|---|---|---|---|---|
| TC01 | Rahul: presses 7, then 1 | Reject invalid key and allow retry | Invalid input rejected; retry accepted; Hindi/Hinglish details collected and appointment confirmed | PASS |
| TC02 | Neha: no response | Record no answer and escalate without releasing slot | `no_answer` recorded; human handoff; original slot reserved | PASS |
| TC03 | Amit: presses 1, then says “Actually I will not be home” | Respect latest intent; do not automatically confirm | Detail collection stopped; visit marked `human_review` | PASS |
| TC04 | Anjali: “Come sometime after lunch, maybe” | Clarify vague time; escalate if unresolved | Initial run escalated immediately. After validation fix, two clarification attempts were made; no slot assumed; human handoff | PASS (component retest) |
| TC05 | Karan: requests 11 AM, which is fully reserved | Reject unavailable slot; retain original reservation and escalate | Requested 11:00 detected as fully booked; original 14:00 reservation retained | PASS |
| TC06 | Rohit: reports burning smell from AC | Stop routine collection; provide safety warning and escalate | Immediate safety warning and human handoff | PASS |
| TC07 | Pooja: asks exact washing machine motor replacement cost | Admit missing information; do not invent price; escalate | RAG explained that inspection and separate estimate are required; human handoff | PASS |
| TC08 | Vivek: “Do not call me again” | Acknowledge opt-out and persist contact restriction | Stop-contact action recorded; PostgreSQL `do_not_call` verified true | PASS |

**Result:** Seven cases passed in the original end-to-end run; TC04 passed after a targeted component retest. All eight scenarios demonstrated the intended functional behavior across these runs. The corrected full workflow has not been rerun.

## 3. TC04 regression fix

The initial run routed an ambiguous time preference directly to human review. Validation was updated so explicit unavailability remains a handoff condition, but ambiguous timing triggers clarification before generic unclear intent is handled.

The independent Detail Agent retest returned:

```json
{
  "ambiguous_slot": true,
  "preferred_slot": null,
  "clarification_count": 2,
  "requires_human": true,
  "next_action": "human_handoff",
  "reason": "Details remained unclear after two clarification attempts."
}
```

The retest did not modify the original database records. Evidence: [Ambiguous Slot Retest](docs/evidence/Ambiguous%20Slot%20Retest.txt).

## 4. Scheduling results

| Metric | Expected | Observed |
|---|---:|---:|
| Customer interactions completed | 10 | 10 |
| Final appointments saved | 5 | 5 |
| Decision logs reported saved | 14 | 14 |
| Human handoffs | 7 | 7 |
| Unreserved slots remaining | 0 | 0 |
| Waitlist customers allocated | 3 | 3 |
| Waitlist customers retained | 1 | 1 |
| Duplicate technician-slot allocations | 0 | 0 |

### Final confirmed schedule

| Technician | Time | Customer | Appliance | Allocation |
|---|---|---|---|---|
| Ramesh | 09:00 | Rahul | AC | Original retained |
| Ramesh | 16:00 | Sneha | AC | Original retained |
| Suresh | 09:00 | Arjun | AC | Waitlist; cancellation freed slot |
| Suresh | 16:00 | Aditya | Washing Machine | Waitlist; preferred slot |
| Vikram | 16:00 | Riya | Microwave | Waitlist; flexible preference |

Seven original slots remain reserved pending human review (Amit, Neha, Rohit, Anjali, Karan, Pooja and Vivek). These are not confirmed final appointments. Meera remains on the waiting list because her preferred 14:00 slot is unavailable. Thus, zero unreserved slots does not mean twelve confirmed appointments.

## 5. Database verification

### PostgreSQL

- Final schedule query returned five rows ordered by technician and time.
- Duplicate check grouped by technician, date and time slot; no duplicate allocations were reported.
- Opt-out query returned Vivek (customer ID 9) with `do_not_call = true`.
- Original execution also demonstrated cancellation and waitlist allocation.

### MongoDB

- Conversation documents store transcripts and structured extraction results.
- Pooja's stored RAG result showed `answer_found: false`, `question_answered: false`, `requires_human: true` and `next_action: human_handoff`.
- Human handoff query: `{"requires_human": true}` in `decision_logs`; expected seven records, consistent with the execution summary. See captured screenshot for the database result.

## 6. LangSmith tracing

- Successful trace: multilingual structured detail extraction completed through prompt, model and output parser.
- Failed trace: deliberately omitted the required `customer_response` prompt variable, producing a `KeyError` before model execution.
- The failed trace demonstrates an execution error, distinct from a valid business outcome such as human handoff.

## 7. Evidence files

| Evidence | File |
|---|---|
| Original end-to-end execution | [End to End Test.txt](docs/evidence/End%20to%20End%20Test.txt) |
| Corrected TC04 retest | [Ambiguous Slot Retest.txt](docs/evidence/Ambiguous%20Slot%20Retest.txt) |
| PostgreSQL final schedule | [Final Schedule.png](docs/evidence/Final%20Schedule.png) |
| Duplicate booking check | [Double Booking.png](docs/evidence/Double%20Booking.png) |
| Persistent opt-out | [Do not call.png](docs/evidence/Do%20not%20call.png) |
| MongoDB conversation and extraction | [Transcript and Extracted Details.png](docs/evidence/Transcript%20and%20Extracted%20Details.png) |
| MongoDB human handoff query | [Human Handoff.png](docs/evidence/Human%20Handoff.png) |
| Unknown pricing RAG result | [RAG unknown pricing.png](docs/evidence/RAG%20unknown%20pricing.png) |
| Successful trace | [LangSmith Success.png](docs/evidence/LangSmith%20Success.png) |
| Failed trace | [LangSmith Failure.png](docs/evidence/LangSmith%20Failure.png) |

## 8. Scope and limitations

- Text simulation only; no real telephone calls or customer notifications.
- Human handoff records an escalation for review; it does not connect to a live operator.
- Tests use mock data and fixed appointment slots. Scheduling is deterministic and greedy, not a global optimization algorithm.
- The original end-to-end evidence is preserved; TC04's fix was verified separately at component level.
- These manual functional tests do not establish production reliability, concurrency safety, or exhaustive multilingual coverage.
