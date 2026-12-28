from typing import TypedDict, Literal


class CustomerState(TypedDict, total=False):

    # Customer and appointment information
    customer_id: int
    visit_id: int
    customer_name: str
    appliance: str
    original_slot: str

    # Calling Agent
    call_response: str | None
    call_status: Literal[
        "confirmed",
        "cancelled",
        "reschedule",
        "no_answer",
        "invalid_input",
        "do_not_call"
    ]
    retry_count: int

    next_action: Literal[
    "human_handoff",
    "cancel",
    "clarify",
    "rag",
    "schedule",
    "stop_contact"
    ]

    reason: str

    # Detail Agent
    appliance_problem: str | None
    landmark: str | None
    preferred_slot: str | None
    language: str | None
    intent: str
    ambiguous_slot: bool
    customer_question: str | None
    clarification_count: int

    # Conversation history
    transcript: list[dict]

    # Safety and human intervention
    urgent: bool
    requires_human: bool
    do_not_call: bool

    # Decision
    decision: str
    reason: str

    #rag agent
    rag_answer: str | None
    answer_found: bool
    question_answered: bool
    rag_reason: str | None