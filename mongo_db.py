import os
from pymongo import MongoClient
from dotenv import load_dotenv
from datetime import datetime, timezone
from state import CustomerState

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")

if not MONGODB_URI:
    raise ValueError("MONGODB_URI is missing from the .env file")

client = MongoClient(MONGODB_URI)

db = client["voice_agent"]

conversations = db["conversations"]
decision_logs = db["decision_logs"]


def save_conversation(state: CustomerState):

    document = {
        "visit_id": state["visit_id"],
        "customer_id": state["customer_id"],
        "language": state.get("language"),
        "call_status": state.get("call_status"),
        "transcript": state.get("transcript", []),

        "extracted_details": {
            "appliance_problem": state.get("appliance_problem"),
            "landmark": state.get("landmark"),
            "preferred_slot": state.get("preferred_slot"),
            "intent": state.get("intent"),
            "ambiguous_slot": state.get("ambiguous_slot", False),
            "customer_question": state.get("customer_question")
        },

        "rag_details": {
            "answer": state.get("rag_answer"),
            "answer_found": state.get("answer_found"),
            "question_answered": state.get("question_answered"),
            "reason": state.get("rag_reason")
        } if state.get("customer_question") else None,

        "urgent": state.get("urgent", False),
        "requires_human": state.get("requires_human", False),
        "do_not_call": state.get("do_not_call", False),
        "clarification_count": state.get("clarification_count", 0),
        "next_action": state.get("next_action"),
        "reason": state.get("reason"),
        "created_at": datetime.now(timezone.utc)
    }

    result = conversations.insert_one(document)

    return result.inserted_id


#saving decision logs
def save_decision_logs(decisions):

    if not decisions:
        return 0

    documents = []

    for decision in decisions:

        document = {
            **decision,
            "created_at": datetime.now(timezone.utc)
        }

        documents.append(document)

    result = decision_logs.insert_many(documents)

    return len(result.inserted_ids)