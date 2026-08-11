"""Base repository pagination helpers (pure unit-level shape checks)."""

from app.utils.pagination import PageParams


def test_page_params_offset():
    p = PageParams(page=3, page_size=15)
    assert p.offset == 30
    assert p.limit == 15
