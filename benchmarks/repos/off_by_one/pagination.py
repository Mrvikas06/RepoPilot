"""Pagination helper with an off-by-one slicing defect."""


def paginate(items: list[int], page: int, page_size: int) -> list[int]:
    if page < 1 or page_size < 1:
        raise ValueError("page and page_size must be >= 1")
    start = (page - 1) * page_size
    end = start + page_size + 1  # BUG: off-by-one (+ 1)
    return items[start:end]
