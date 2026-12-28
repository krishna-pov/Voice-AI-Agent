from state import CustomerState

def calling_agent(state: CustomerState):

    response = state.get("call_response")
    retry_count = state.get("retry_count")

    if response is None or not response.strip():
        status = "no_answer"
        reply = "Customer did not answer."

    elif response.strip() == "1":
        status = "confirmed"
        reply = "Thank you for confirming your Appointment"

    elif response.strip() == "2":
        status = "cancelled"
        reply = "Your cancellation request has been recorded."

    elif response.strip() == "3":
            status = "reschedule"
            reply = "Let us find another suitable time for you."

    elif response.strip().lower() == "do not call me again":
            status = "do_not_call"
            reply = "Understood! We won't be calling you again."

    else:
        status = "invalid_input"
        retry_count += 1

        if retry_count >= 2:
            reply = "We could not process your response. Our team will review your appointment."
        else:
            reply = "Invalid input. Please press 1, 2 or 3."

    requires_human= (
         status == "no_answer"
         or (status == "invalid_input" and retry_count >= 2)
    )

    transcript = state.get("transcript", []) + [
         {"role": "customer", "message": response},
         {"role": "agent", "message" : reply}
    ]

    return {
         "call_status": status,
         "retry_count": retry_count,
         "transcript": transcript,
         "requires_human": requires_human or status == "do_not_call",
         "do_not_call": status == "do_not_call"
    }
