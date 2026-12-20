from typing import Optional

USERS = {1: {"name": "Ada", "email": "ada@example.com"}}


def find_user(user_id: int) -> Optional[dict]:
    return USERS.get(user_id)


def email_domain(user_id: int) -> str:
    user = find_user(user_id)
    return user["email"].split("@")[1]
