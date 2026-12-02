import re


def validate_password(p: str) -> list[str]:
    errors: list[str] = []
    if len(p) < 8:
        errors.append("Password must be at least 8 characters long")
    if not re.search(r"\d", p):
        errors.append("Password must contain at least one digit")
    if not re.search(r"[A-Z]", p):
        errors.append("Password must contain at least one uppercase letter")
    return errors


def validate_age(age: int) -> bool:
    if isinstance(age, bool) or not isinstance(age, int):
        raise TypeError("Age must be an integer")
    return 18 <= age <= 65