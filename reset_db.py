from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from database import get_connection
from mongo_db import conversations, decision_logs


tomorrow = datetime.now(
    ZoneInfo("Asia/Kolkata")
).date() + timedelta(days=1)


confirmation = input("Reset all mock application data? (yes/no): ")

if confirmation.strip().lower() != "yes":
    raise SystemExit("Reset cancelled.")


# Reset PostgreSQL
with get_connection() as conn:
    with conn.cursor() as cur:

        cur.execute("DELETE FROM final_schedule")

        cur.execute("DELETE FROM call_responses")

        cur.execute(
            "UPDATE customers SET do_not_call = FALSE"
        )

        cur.execute(
            """
            UPDATE visits
            SET status = 'pending', visit_date = %s, preferred_slot = NULL
            """,
            (tomorrow,)
        )

        cur.execute(
            """
            UPDATE waiting_list
            SET status = 'waiting', requested_date = %s
            """,
            (tomorrow,)
        )

print("PostgreSQL reset successfully.")


# Reset MongoDB
conversations.delete_many({})
decision_logs.delete_many({})

print("MongoDB reset successfully.")

print(f"Appointments scheduled for: {tomorrow}")
print("Development database reset complete.")