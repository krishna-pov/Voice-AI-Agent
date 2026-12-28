from langgraph.graph import StateGraph, START, END
from state import CustomerState
from calling_agent import calling_agent
from detail_agent import detail_agent
from rag_agent import rag_agent

from database import (
    save_call_response,
    update_visit_status
)

from mongo_db import save_conversation

def call_input_node(state: CustomerState):

    response = input("Customer response: ")

    return {
        "call_response": response.strip() or None
    }

def save_call_node(state: CustomerState):

    save_call_response(state)

    print("Agent:", state["transcript"][-1]["message"])

    return {}

def cancellation_node(state: CustomerState):

    return {
        "next_action": "cancel",
        "reason": "Customer cancelled the appointment.",
        "requires_human": False
    }

def human_handoff_node(state: CustomerState):

    reason = state.get("reason")

    if not reason:

        if state["call_status"] == "no_answer":
            reason = "Customer did not answer."

        elif state["call_status"] == "invalid_input":
            reason = "Customer provided repeated invalid input."

        else:
            reason = "Customer interaction requires human review."

    if state.get("urgent"):

        message = (
            "Please stop using the appliance and disconnect "
            "the power only if it is safe to do so. "
            "Our team needs to review this urgently."
        )

    else:

        message = "Our team will review your request."

    print("Agent:", message)

    transcript = state.get("transcript", []) + [
        {
            "role": "agent",
            "message": message
        }
    ]

    return {
        "requires_human": True,
        "next_action": "human_handoff",
        "reason": reason,
        "transcript": transcript
    }

def stop_contact_node(state: CustomerState):

    return {
        "do_not_call": True,
        "requires_human": True,
        "next_action": "stop_contact",
        "reason": "Customer requested no further calls."
    }

def finalize_node(state: CustomerState):

    if state["call_status"] in ("confirmed", "reschedule"):

        final_status = update_visit_status(state)

    elif state["call_status"] in (
        "invalid_input",
        "do_not_call"
    ):

        final_status = "human_review"

    else:

        final_status = state["call_status"]

    conversation_id = save_conversation(state)

    print("\n--- Interaction Summary ---")
    print("Customer:", state["customer_name"])
    print("Initial call status:", state["call_status"])
    print("Final visit status:", final_status)
    print("Next action:", state["next_action"])
    print("Reason:", state["reason"])
    print("Conversation ID:", conversation_id)

    return {}


def route_after_call(state: CustomerState):

    status = state["call_status"]

    if status == "invalid_input":

        if state["requires_human"]:
            return "human_handoff"

        return "call_input"

    elif status in ("confirmed", "reschedule"):

        return "detail_agent"

    elif status == "cancelled":

        return "cancellation"

    elif status == "do_not_call":

        return "stop_contact"

    else:

        return "human_handoff"


def route_after_detail(state: CustomerState):

    action = state["next_action"]

    if action == "rag":
        return "rag_agent"

    elif action == "human_handoff":
        return "human_handoff"

    elif action == "stop_contact":
        return "stop_contact"

    elif action == "cancel":
        return "cancellation"

    elif action == "schedule":
        return "finalize"

    else:
        return "human_handoff"


def route_after_rag(state: CustomerState):

    if state["next_action"] == "schedule":
        return "finalize"

    elif state["next_action"] == "stop_contact":
        return "stop_contact"

    elif state["next_action"] == "cancel":
        return "cancellation"

    else:
        return "human_handoff"


builder = StateGraph(CustomerState)

# Register nodes

builder.add_node("call_input", call_input_node)
builder.add_node("calling_agent", calling_agent)
builder.add_node("save_call", save_call_node)
builder.add_node("detail_agent", detail_agent)
builder.add_node("rag_agent", rag_agent)
builder.add_node("cancellation", cancellation_node)
builder.add_node("human_handoff", human_handoff_node)
builder.add_node("stop_contact", stop_contact_node)
builder.add_node("finalize", finalize_node)

# Fixed edges

builder.add_edge(START, "call_input")
builder.add_edge("call_input", "calling_agent")
builder.add_edge("calling_agent", "save_call")

# Conditional edges

builder.add_conditional_edges(
    "save_call",
    route_after_call,
    {
        "call_input": "call_input",
        "detail_agent": "detail_agent",
        "cancellation": "cancellation",
        "stop_contact": "stop_contact",
        "human_handoff": "human_handoff"
    }
)

builder.add_conditional_edges(
    "detail_agent",
    route_after_detail,
    {
        "rag_agent": "rag_agent",
        "human_handoff": "human_handoff",
        "stop_contact": "stop_contact",
        "cancellation": "cancellation",
        "finalize": "finalize"
    }
)

builder.add_conditional_edges(
    "rag_agent",
    route_after_rag,
    {
        "finalize": "finalize",
        "human_handoff": "human_handoff",
        "stop_contact": "stop_contact",
        "cancellation": "cancellation"
    }
)

# Terminal paths

builder.add_edge("cancellation", "finalize")
builder.add_edge("human_handoff", "finalize")
builder.add_edge("stop_contact", "finalize")

builder.add_edge("finalize", END)

# Compile graph

customer_graph = builder.compile()




if __name__ == "__main__":

    print("Customer graph compiled successfully.")

    print(customer_graph.get_graph().draw_mermaid())