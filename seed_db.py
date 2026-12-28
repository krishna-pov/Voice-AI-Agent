from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from database import get_connection

tomorrow = datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1)

customers = [
    ("Rahul", "MOCK001", "Civil Lines"),
    ("Priya", "MOCK002", "Shastri Nagar"),
    ("Amit", "MOCK003", "Kamla Nagar"),
    ("Neha", "MOCK004", "Dayal Bagh"),
    ("Rohit", "MOCK005", "Sikandra"),
    ("Anjali", "MOCK006", "Tajganj"),
    ("Karan", "MOCK007", "Balkeshwar"),
    ("Pooja", "MOCK008", "Shahganj"),
    ("Vivek", "MOCK009", "Trans Yamuna"),
    ("Sneha", "MOCK010", "Khandari"),
    ("Arjun", "MOCK011", "Civil Lines"),
    ("Meera", "MOCK012", "Kamla Nagar"),
    ("Aditya", "MOCK013", "Sikandra"),
    ("Riya", "MOCK014", "Dayal Bagh"),
]

technicians = [
    ("Ramesh",),
    ("Suresh",),
    ("Vikram",),
]


with get_connection() as conn:
    with conn.cursor() as cur:

        cur.execute("SELECT COUNT(*) FROM customers")

        if cur.fetchone()[0] > 0:
            raise SystemExit("Database already contains customers.")

        customer_ids = []

        for customer in customers:
            cur.execute(
                """
                INSERT INTO customers (name, phone, address)
                VALUES (%s, %s, %s)
                RETURNING customer_id
                """,
                customer
            )

            customer_ids.append(cur.fetchone()[0])

        technician_ids = []

        for technician in technicians:
            cur.execute(
                """
                INSERT INTO technicians (name)
                VALUES (%s)
                RETURNING technician_id
                """,
                technician
            )

            technician_ids.append(cur.fetchone()[0])


        visits = [
            (customer_ids[0], technician_ids[0], tomorrow, "09:00", "AC"),
            (customer_ids[1], technician_ids[1], tomorrow, "09:00", "Washing Machine"),
            (customer_ids[2], technician_ids[2], tomorrow, "09:00", "Refrigerator"),
            (customer_ids[3], technician_ids[0], tomorrow, "11:00", "Microwave"),
            (customer_ids[4], technician_ids[1], tomorrow, "11:00", "AC"),
            (customer_ids[5], technician_ids[2], tomorrow, "11:00", "Water Purifier"),
            (customer_ids[6], technician_ids[0], tomorrow, "14:00", "Refrigerator"),
            (customer_ids[7], technician_ids[1], tomorrow, "14:00", "Washing Machine"),
            (customer_ids[8], technician_ids[2], tomorrow, "14:00", "Geyser"),
            (customer_ids[9], technician_ids[0], tomorrow, "16:00", "AC"),
        ]

        cur.executemany(
            """
            INSERT INTO visits (
                customer_id, technician_id,
                visit_date, time_slot, appliance
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            visits
        )


        waiting_list = [
            (customer_ids[10], "AC", tomorrow, "09:00"),
            (customer_ids[11], "Refrigerator", tomorrow, "14:00"),
            (customer_ids[12], "Washing Machine", tomorrow, "16:00"),
            (customer_ids[13], "Microwave", tomorrow, None),
        ]

        cur.executemany(
            """
            INSERT INTO waiting_list (
                customer_id, appliance,
                requested_date, preferred_slot
            )
            VALUES (%s, %s, %s, %s)
            """,
            waiting_list
        )


print("Mock data inserted successfully.")
print(f"Scheduled date: {tomorrow}")