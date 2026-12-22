"""User profile formatter with a missing None guard."""


def normalize_email(raw_email: str | None) -> str:
    return raw_email.strip().lower()  # BUG: AttributeError when raw_email is None
