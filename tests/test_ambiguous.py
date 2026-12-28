from detail_agent import detail_agent
from pprint import pprint

state = {
    "customer_id": 6,
    "visit_id": 6,
    "customer_name": "Anjali",
    "appliance": "Water Purifier",
    "original_slot": "11:00",
    "call_status": "confirmed",
    "transcript": [],
    "requires_human": False,
    "urgent": False,
    "do_not_call": False
}

result = detail_agent(state)

pprint(result)