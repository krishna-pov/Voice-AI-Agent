from pprint import pprint
from database import (
    get_tomorrow_visits,
    get_technicians,
    get_waiting_list,
    save_final_schedule
)
from mongo_db import save_decision_logs
from langsmith import traceable


TIME_SLOTS = ["09:00", "11:00", "14:00", "16:00"]

from database import (
    get_tomorrow_visits,
    get_technicians,
    get_waiting_list
)

def build_occupancy(visits, technicians):

    occupancy = {}

    for technician in technicians:

        technician_id = technician["technician_id"]

        for slot in TIME_SLOTS:

            occupancy[(technician_id, slot)] = None

    for visit in visits:

        if visit["status"] == "cancelled":
            continue

        technician_id = visit["technician_id"]

        slot = visit["original_slot"].strftime("%H:%M")

        occupancy[(technician_id, slot)] = visit["visit_id"]

    return occupancy

# availability function
def get_available_technicians(occupancy, requested_slot):

    available = []

    for (technician_id, slot), visit_id in occupancy.items():

        if slot == requested_slot and visit_id is None:

            available.append(technician_id)

    return available

#implement initial visit processing
def process_initial_visits(visits):

    final_schedule = []
    decisions = []
    reschedule_requests = []

    for visit in visits:

        status = visit["status"]
        original_slot = visit["original_slot"].strftime("%H:%M")

        if status == "confirmed":

            action = "confirmed"
            reason = "Original appointment retained."

            final_schedule.append({
                "customer_id": visit["customer_id"],
                "technician_id": visit["technician_id"],
                "visit_id": visit["visit_id"],
                "waitlist_id": None,
                "visit_date": visit["visit_date"],
                "time_slot": original_slot,
                "reason": reason
            })

        elif status == "cancelled":

            action = "cancelled"
            reason = "Customer cancelled; original slot released."

        elif status == "reschedule":

            reschedule_requests.append(visit)
            continue

        elif status == "no_answer":

            action = "human_handoff"
            reason = "Customer did not answer; original slot reserved."

        elif status == "human_review":

            action = "human_handoff"
            reason = "Customer interaction requires human review; original slot reserved."

        else:

            action = "human_handoff"
            reason = "Customer interaction is incomplete; original slot reserved."

        decisions.append({
            "customer_id": visit["customer_id"],
            "visit_id": visit["visit_id"],
            "waitlist_id": None,
            "action": action,
            "reason": reason,
            "requires_human": action == "human_handoff",
            "schedule_date": str(visit["visit_date"]),
            "allocation": {
                "technician_id": visit["technician_id"],
                "time_slot": original_slot
            } if action == "confirmed" else None
        })

    return final_schedule, decisions, reschedule_requests


def process_reschedules(
    reschedule_requests,
    occupancy,
    final_schedule,
    decisions
):

    for visit in reschedule_requests:

        visit_id = visit["visit_id"]
        original_technician = visit["technician_id"]
        original_slot = visit["original_slot"].strftime("%H:%M")

        preferred_slot = visit["preferred_slot"]

        if preferred_slot is not None:
            preferred_slot = preferred_slot.strftime("%H:%M")

        selected_technician = None

        if preferred_slot not in TIME_SLOTS:

            reason = "No valid preferred slot was provided."

        elif preferred_slot == original_slot:

            selected_technician = original_technician
            reason = "Customer selected the original appointment slot."

        else:

            available = get_available_technicians(
                occupancy,
                preferred_slot
            )

            if original_technician in available:

                selected_technician = original_technician
                reason = "Requested slot available with original technician."

            elif available:

                selected_technician = available[0]
                reason = "Requested slot allocated with an alternative technician."

            else:

                reason = (
                    f"Requested slot {preferred_slot} is fully booked; "
                    "original reservation retained."
                )

        if selected_technician is not None:

            if preferred_slot != original_slot:

                occupancy[
                    (selected_technician, preferred_slot)
                ] = visit_id

                occupancy[
                    (original_technician, original_slot)
                ] = None

                action = "rescheduled"

            else:

                action = "confirmed"

            final_schedule.append({
                "customer_id": visit["customer_id"],
                "technician_id": selected_technician,
                "visit_id": visit_id,
                "waitlist_id": None,
                "visit_date": visit["visit_date"],
                "time_slot": preferred_slot,
                "reason": reason
            })

        else:

            action = "human_handoff"

        decisions.append({
            "customer_id": visit["customer_id"],
            "visit_id": visit_id,
            "waitlist_id": None,
            "action": action,
            "reason": reason,
            "requires_human": action == "human_handoff",
            "schedule_date": str(visit["visit_date"]),
            "allocation": {
                "technician_id": selected_technician,
                "time_slot": preferred_slot
            } if selected_technician is not None else None
        })

    return final_schedule, decisions

# giving slots to waitlisted users
def process_waitlist(
    waiting_list,
    occupancy,
    final_schedule,
    decisions
):

    for customer in waiting_list:

        waitlist_id = customer["waitlist_id"]
        preferred_slot = customer["preferred_slot"]

        if preferred_slot is not None:
            preferred_slot = preferred_slot.strftime("%H:%M")

        selected_technician = None
        selected_slot = None

        if preferred_slot is not None:

            available = get_available_technicians(
                occupancy,
                preferred_slot
            )

            if available:
                selected_technician = available[0]
                selected_slot = preferred_slot

        else:

            for slot in TIME_SLOTS:

                available = get_available_technicians(
                    occupancy,
                    slot
                )

                if available:
                    selected_technician = available[0]
                    selected_slot = slot
                    break

        if selected_technician is not None:

            occupancy[
                (selected_technician, selected_slot)
            ] = f"waitlist_{waitlist_id}"

            action = "waitlist_allocated"

            if preferred_slot is not None:
                reason = "Preferred slot allocated from available capacity."
            else:
                reason = "Earliest available slot allocated to flexible customer."

            final_schedule.append({
                "customer_id": customer["customer_id"],
                "technician_id": selected_technician,
                "visit_id": None,
                "waitlist_id": waitlist_id,
                "visit_date": customer["requested_date"],
                "time_slot": selected_slot,
                "reason": reason
            })

        else:

            action = "waitlist_retained"

            if preferred_slot is not None:
                reason = (
                    f"Preferred slot {preferred_slot} unavailable; "
                    "customer retained on waiting list."
                )
            else:
                reason = "No available capacity; customer retained on waiting list."

        decisions.append({
            "customer_id": customer["customer_id"],
            "visit_id": None,
            "waitlist_id": waitlist_id,
            "action": action,
            "reason": reason,
            "requires_human": False,
            "schedule_date": str(customer["requested_date"]),
            "allocation": {
                "technician_id": selected_technician,
                "time_slot": selected_slot
            } if selected_technician is not None else None
        })

    return final_schedule, decisions


def validate_schedule(final_schedule):

    occupied_slots = set()

    for appointment in final_schedule:

        key = (
            appointment["technician_id"],
            appointment["visit_date"],
            appointment["time_slot"]
        )

        if key in occupied_slots:

            raise ValueError(
                f"Double booking detected: {key}"
            )

        occupied_slots.add(key)

    return True

@traceable(
    name="Decision Agent",
    run_type="chain"
)
def decision_agent():

    visits = get_tomorrow_visits()
    technicians = get_technicians()
    waiting_list = get_waiting_list()

    if not visits:
        raise ValueError("No visits found for scheduling.")

    schedule_date = visits[0]["visit_date"]

    occupancy = build_occupancy(
        visits,
        technicians
    )

    final_schedule, decisions, reschedule_requests = (
        process_initial_visits(visits)
    )

    final_schedule, decisions = process_reschedules(
        reschedule_requests,
        occupancy,
        final_schedule,
        decisions
    )

    final_schedule, decisions = process_waitlist(
        waiting_list,
        occupancy,
        final_schedule,
        decisions
    )

    validate_schedule(final_schedule)

    saved_appointments = save_final_schedule(
        final_schedule,
        decisions,
        schedule_date
    )

    saved_decisions = save_decision_logs(decisions)

    return {
        "final_schedule": final_schedule,
        "decisions": decisions,
        "saved_appointments": saved_appointments,
        "saved_decisions": saved_decisions,
        "available_slots": sum(
            value is None
            for value in occupancy.values()
        )
    }

if __name__ == "__main__":

    from datetime import time

    visits = get_tomorrow_visits()
    technicians = get_technicians()
    waiting_list = get_waiting_list()

    # Simulated customer outcomes
    visits[0]["status"] = "confirmed"
    visits[1]["status"] = "cancelled"

    visits[2]["status"] = "reschedule"
    visits[2]["preferred_slot"] = time(16, 0)

    visits[3]["status"] = "no_answer"
    visits[4]["status"] = "human_review"

    for visit in visits[5:]:
        visit["status"] = "confirmed"

    occupancy = build_occupancy(visits, technicians)

    final_schedule, decisions, reschedule_requests = (
        process_initial_visits(visits)
    )

    final_schedule, decisions = process_reschedules(
        reschedule_requests,
        occupancy,
        final_schedule,
        decisions
    )

    # NEW: Allocate waitlist customers
    final_schedule, decisions = process_waitlist(
        waiting_list,
        occupancy,
        final_schedule,
        decisions
    )

    validate_schedule(final_schedule)

    print("Schedule validation passed.")

    confirmation = input(
    "Save simulated schedule to databases? (yes/no): "
    )

    if confirmation.strip().lower() == "yes":

        saved_appointments = save_final_schedule(
            final_schedule,
            decisions,
            visits[0]["visit_date"]
        )

        saved_decisions = save_decision_logs(decisions)

        print("Saved appointments:", saved_appointments)
        print("Saved decisions:", saved_decisions)

    print("\n--- Occupancy Matrix ---")
    pprint(occupancy)

    print("\n--- Final Schedule ---")
    pprint(final_schedule)

    print("\n--- Waitlist Decisions ---")

    for decision in decisions:
        if decision["waitlist_id"] is not None:
            pprint(decision)

    print("\nFinal Allocations:", len(final_schedule))
    print("Total Decisions:", len(decisions))

    print("Available Slots:", sum(
        value is None
        for value in occupancy.values()
    ))