import pytest
from cart import calculate_total


@pytest.fixture
def sample_cart():
    return [
        {"name": "Keyboard", "price": 100.0, "quantity": 1},
        {"name": "Mouse", "price": 50.0, "quantity": 2},
    ]


def test_cart_total_without_discount(sample_cart):
    assert calculate_total(sample_cart) == 200.0


def test_cart_total_with_discount(sample_cart):
    assert calculate_total(sample_cart, discount_percent=15.0) == 170.0


def test_cart_invalid_discount(sample_cart):
    with pytest.raises(ValueError):
        calculate_total(sample_cart, discount_percent=150.0)