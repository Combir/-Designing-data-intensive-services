import json
import urllib.request


def fetch_user_age_from_api(user_id: int) -> int:
    url = f"https://example.api/users/{user_id}"
    with urllib.request.urlopen(url, timeout=5) as response:
        data = json.loads(response.read().decode("utf-8"))
    return int(data["age"])


def get_user_age(user_id: int) -> str:
    age = fetch_user_age_from_api(user_id)
    if age < 18:
        return "minor"
    return "adult"