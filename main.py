from pprint import pprint
from database import get_pending_visits
from state import CustomerState
from workflow import customer_graph
from decision_agent import decision_agent
from dotenv import load_dotenv

load_dotenv()


def main():

    visits = get_pending_visits()

    print(f"Total pending visits: {len(visits)}")

    if not visits:
        print("No pending visits found.")
        return

    for visit in visits:

        state: CustomerState = {
            **visit,
            "original_slot": visit["original_slot"].strftime("%H:%M"),
            "retry_count": 0,
            "transcript": [],
            "urgent": False,
            "requires_human": False,
            "do_not_call": False
        }

        message = (
            f"Hello {state['customer_name']}! "
            f"Your {state['appliance']} repair visit "
            f"is scheduled for tomorrow at "
            f"{state['original_slot']}.\n"
            "Press 1 to confirm, 2 to cancel, 3 to reschedule."
        )

        print("\n" + "=" * 60)
        print(message)

        state["transcript"].append({
            "role": "agent",
            "message": message
        })

        # Execute LangGraph customer workflow
        customer_graph.invoke(
            state,
            config={
                "run_name": f"Customer Visit {state['visit_id']}",
                "tags": ["customer-workflow"],
                "metadata": {
                    "visit_id": state["visit_id"],
                    "customer_id": state["customer_id"]
                }
            }
        )

    print("\n" + "=" * 60)
    print("ALL CUSTOMER INTERACTIONS COMPLETED")
    print("=" * 60)

    print("\nGenerating tomorrow's final schedule...")

    result = decision_agent()

    print("\n--- FINAL SCHEDULE ---")
    pprint(result["final_schedule"])

    print("\n--- DECISION LOGS ---")
    pprint(result["decisions"])

    print("\n--- SCHEDULING SUMMARY ---")

    print("Appointments saved:", result["saved_appointments"])
    print("Decisions saved:", result["saved_decisions"])
    print("Available slots:", result["available_slots"])

    human_handoffs = sum(
        decision["requires_human"]
        for decision in result["decisions"]
    )

    print("Human handoffs:", human_handoffs)

    print("\nWorkflow completed successfully.")


if __name__ == "__main__":
    main()