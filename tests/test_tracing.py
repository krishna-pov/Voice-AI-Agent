from dotenv import load_dotenv

load_dotenv()

from detail_agent import detail_chain
from pprint import pprint

result = detail_chain.invoke(
    {
        "appliance": "AC",
        "original_slot": "09:00",
        "call_status": "confirmed",
        "customer_response": (
            "AC thanda nahi kar raha hai. "
            "Ghar SBI bank ke paas hai. "
            "Subah 9 baje aa jaiye."
        )
    },
    config={
        "run_name": "Successful Detail Extraction",
        "tags": ["success-test", "detail-agent"]
    }
)

pprint(result.model_dump())


print("\n--- Testing Failed Trace ---")

try:
    detail_chain.invoke(
        {
            "appliance": "AC",
            "original_slot": "09:00",
            "call_status": "confirmed"
        },
        config={
            "run_name": "Failed Detail Extraction",
            "tags": ["failure-test", "detail-agent"]
        }
    )

except Exception as e:
    print("Expected failure:", type(e).__name__)
    print(e)