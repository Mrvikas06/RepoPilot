"""Sample utilities with an unused private helper."""


def format_total(value: int) -> str:
    """Format an integer total."""
    return f"total={value}"


def _obsolete_formatter(value: int) -> str:
    return str(value)
