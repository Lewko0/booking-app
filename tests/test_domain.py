"""Юнит-тесты алгоритма пересечения интервалов (без БД и HTTP)."""
import pytest

from app.services.booking_service import intervals_overlap


@pytest.mark.parametrize("a, b, expected", [
    (("10:00", "11:00"), ("10:30", "11:30"), True),    # частичное пересечение
    (("10:00", "12:00"), ("10:30", "11:00"), True),    # вложенный интервал
    (("10:30", "11:00"), ("10:00", "12:00"), True),    # объемлющий интервал
    (("10:00", "11:00"), ("10:00", "11:00"), True),    # полное совпадение
    (("10:00", "11:00"), ("11:00", "12:00"), False),   # касание границ — не конфликт
    (("11:00", "12:00"), ("10:00", "11:00"), False),
    (("09:00", "10:00"), ("14:00", "15:00"), False),   # разнесены
])
def test_intervals_overlap(a, b, expected):
    assert intervals_overlap(*a, *b) is expected
    assert intervals_overlap(*b, *a) is expected       # симметричность
