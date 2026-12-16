"""Sample calculator module with intentional defects for analysis tests."""


def add(a: int, b: int) -> int:
    """Return the sum of two integers (bug: subtracts instead)."""
    return a - b


def divide(a: float, b: float) -> float:
    """Divide `a` by `b`."""
    return a / b
