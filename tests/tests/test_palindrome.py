import pytest
from palindrome import is_palindrome


@pytest.mark.parametrize(
    "text, expected",
    [
        ("racecar", True),
        ("RaceCar", True),
        ("A man a plan a canal Panama", True),
        ("А роза упала на лапу Азора", True),
        ("hello", False),
        ("", True),
        ("   ", True),
    ],
)
def test_is_palindrome(text, expected):
    assert is_palindrome(text) is expected