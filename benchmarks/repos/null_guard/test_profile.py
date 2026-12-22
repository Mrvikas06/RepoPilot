from profile import normalize_email


def test_normalize_email_handles_none() -> None:
    assert normalize_email("  Alice@Example.COM ") == "alice@example.com"
    assert normalize_email(None) == ""
