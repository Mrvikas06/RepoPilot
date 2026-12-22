from pagination import paginate


def test_paginate_returns_exact_page_size() -> None:
    data = [1, 2, 3, 4, 5, 6]
    assert paginate(data, page=1, page_size=2) == [1, 2]
    assert paginate(data, page=2, page_size=2) == [3, 4]
