from state import CustomerState


def validate_details(state: CustomerState):

    if state.get("urgent"):
        action = "human_handoff"
        reason = "Customer reported a potential safety hazard."

    elif state.get("intent") == "do_not_call":
        action = "stop_contact"
        reason = "Customer requested no further calls."

    elif state.get("intent") == "unavailable":
        action = "human_handoff"
        reason = "Customer is unavailable for the appointment."

    elif state.get("ambiguous_slot"):
        action = "clarify"
        reason = "Customer provided an ambiguous time preference."

    elif state.get("intent") == "unclear":
        action = "human_handoff"
        reason = "Customer's appointment intention is unclear."

    elif state.get("ambiguous_slot"):
        action = "clarify"
        reason = "Customer provided an ambiguous time preference."

    elif(
        state.get("customer_question")
        and not state.get("question_answered", False)
    ):
        action = "rag"
        reason="customer asked an additional question."

    elif not state.get("preferred_slot"):
        action = "clarify"
        reason = "No valid preferred time slot was provided."

    elif not state.get("appliance_problem"):
        action = "clarify"
        reason = "Appliance problem is missing."

    elif not state.get("landmark"):
        action = "clarify"
        reason = "Nearby landmark information is missing."

    else:
        action = "schedule"
        reason = "Customer details are complete and valid."

    do_not_call = (
        state.get("do_not_call", False)
        or state.get("intent") == "do_not_call"
    )

    return {
        "next_action": action,
        "reason": reason,
        "requires_human": action in (
            "human_handoff", "stop_contact"
        ),
        "do_not_call": do_not_call
    }