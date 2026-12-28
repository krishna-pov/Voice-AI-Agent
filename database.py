import os
import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing from the .env file")


def get_connection():
    return psycopg.connect(DATABASE_URL)

def get_pending_visits():

    tomorrow = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).date() + timedelta(days=1)

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                Select
                    v.visit_id,
                    v.customer_id,
                    c.name AS customer_name,
                    v.appliance,
                    v.time_slot AS original_slot
                FROM visits v
                JOIN customers c
                    ON v.customer_id = c.customer_id
                WHERE v.visit_date = %s
                    AND v.status = 'pending'
                    AND c.do_not_call = FALSE
                ORDER BY v.visit_id
                """,
                (tomorrow,)
            )

            return cur.fetchall()
        

def save_call_response(state):

    status = state["call_status"]

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(
                """
                INSERT INTO call_responses
                    (visit_id, raw_response, call_status)
                VALUES (%s, %s, %s)
                """,
                (
                    state["visit_id"],
                    state["call_response"],
                    status
                )
            )

            if status == "do_not_call":

                cur.execute(
                    """
                    UPDATE customers
                    SET do_not_call = TRUE
                    WHERE customer_id = %s
                    """,
                    (state["customer_id"],)
                )

                visit_status = "human_review"

            elif status == "invalid_input":

                if state["requires_human"]:
                    visit_status = "human_review"
                else:
                    visit_status = "pending"

            elif status in ("confirmed", "reschedule"):
                visit_status = "pending"

            else:
                visit_status = status

            cur.execute(
                """
                UPDATE visits
                SET status = %s
                WHERE visit_id = %s
                """,
                (visit_status, state["visit_id"])
            )


def update_visit_status(state):

    action = state["next_action"]

    if action == "cancel":
        status = "cancelled"

    elif action in ("human_handoff", "stop_contact"):
        status = "human_review"

    elif action == "schedule":

        if (
            state.get("intent") == "reschedule"
            or state["call_status"] == "reschedule"
            or state.get("preferred_slot") != state["original_slot"]
        ):
            status = "reschedule"

        else:
            status = "confirmed"

    else:
        status = "human_review"

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(
                """
                UPDATE visits
                SET status = %s,
                    preferred_slot = %s
                WHERE visit_id = %s
                """,
                (
                status,
                state.get("preferred_slot"),
                state["visit_id"]
            ))

            if state.get("do_not_call"):

                cur.execute(
                    """
                    UPDATE customers
                    SET do_not_call = TRUE
                    WHERE customer_id = %s
                    """,
                    (state["customer_id"],)
                )

    return status


def get_tomorrow_visits():

    tomorrow = (
        datetime.now(ZoneInfo("Asia/Kolkata")).date()
        + timedelta(days=1)
    )

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:

            cur.execute("""
                SELECT
                    v.visit_id,
                    v.customer_id,
                    c.name AS customer_name,
                    v.technician_id,
                    v.visit_date,
                    v.time_slot AS original_slot,
                    v.preferred_slot,
                    v.appliance,
                    v.status,
                    c.do_not_call
                FROM visits v
                JOIN customers c
                    ON v.customer_id = c.customer_id
                WHERE v.visit_date = %s
                ORDER BY v.visit_id
            """, (tomorrow,))

            return cur.fetchall()


def get_technicians():

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:

            cur.execute("""
                SELECT technician_id, name
                FROM technicians
                ORDER BY technician_id
            """)

            return cur.fetchall()


def get_waiting_list():

    tomorrow = (
        datetime.now(ZoneInfo("Asia/Kolkata")).date()
        + timedelta(days=1)
    )

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:

            cur.execute("""
                SELECT
                    w.waitlist_id,
                    w.customer_id,
                    c.name AS customer_name,
                    w.appliance,
                    w.requested_date,
                    w.preferred_slot,
                    w.created_at
                FROM waiting_list w
                JOIN customers c
                    ON w.customer_id = c.customer_id
                WHERE w.requested_date = %s
                    AND w.status = 'waiting'
                    AND c.do_not_call = FALSE
                ORDER BY w.created_at, w.waitlist_id
            """, (tomorrow,))
            # FIFO implimented by : 
            # ORDER BY w.created_at, w.waitlist_id

            return cur.fetchall()


def save_final_schedule(final_schedule, decisions, schedule_date):

    with get_connection() as conn:

        with conn.cursor() as cur:

            # Prevent accidental regeneration of a saved schedule
            cur.execute("""
                SELECT EXISTS (
                    SELECT 1
                    FROM final_schedule
                    WHERE visit_date = %s
                )
            """, (schedule_date,))

            if cur.fetchone()[0]:

                raise ValueError(
                    "A final schedule already exists for this date."
                )

            # Save allocated appointments
            for appointment in final_schedule:

                cur.execute("""
                    INSERT INTO final_schedule (
                        customer_id,
                        technician_id,
                        visit_id,
                        waitlist_id,
                        visit_date,
                        time_slot,
                        reason
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    appointment["customer_id"],
                    appointment["technician_id"],
                    appointment["visit_id"],
                    appointment["waitlist_id"],
                    appointment["visit_date"],
                    appointment["time_slot"],
                    appointment["reason"]
                ))

            # Update waitlist and unresolved visit statuses
            for decision in decisions:

                if decision["action"] == "waitlist_allocated":

                    cur.execute("""
                        UPDATE waiting_list
                        SET status = 'allocated'
                        WHERE waitlist_id = %s
                    """, (decision["waitlist_id"],))

                elif (
                    decision["action"] == "human_handoff"
                    and decision["visit_id"] is not None
                ):

                    cur.execute("""
                        UPDATE visits
                        SET status = 'human_review'
                        WHERE visit_id = %s
                        AND status IN ('reschedule', 'pending')
                    """, (decision["visit_id"],))

    return len(final_schedule)