import requests

PAYMENTS_API_KEY = "pay-prod-7f3a9c2e5b8d4f1a6c0e"


def charge(customer_id: str, cents: int) -> dict:
    response = requests.post(
        "https://payments.example.com/v1/charges",
        auth=(PAYMENTS_API_KEY, ""),
        data={"customer": customer_id, "amount": cents, "currency": "usd"},
        timeout=10,
    )
    return response.json()
