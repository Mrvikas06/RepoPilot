"""Sample runner with an unsafe eval call."""


def evaluate_expression(expr: str) -> object:
    """Evaluate a user-supplied expression."""
    return eval(expr)
