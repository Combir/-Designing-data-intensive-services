import pytest
from validators import validate_age, validate_password


@pytest.mark.parametrize(
    "password, expected_error_count",
    [
        ("Ab1!", 1),
        ("abcdefgh", 2),
        ("abcdefgh1", 1),
        ("Abcdefgh", 1), 
        ("ValidPass1", 0),
    ],
)
def test_validate_password(password, expected_error_count):
    errors = validate_password(password)
    assert len(errors) == expected_error_count


@pytest.mark.parametrize(
    "age, expected",
    [
        (17, False),
        (18, True),
        (19, True),
        (64, True),
        (65, True),
        (66, False),
        (35, True),
    ],
)
def test_validate_age_valid_int(age, expected):
    assert validate_age(age) is expected


@pytest.mark.parametrize("invalid_age", ["18", 25.5, None, True, False, [18]])
def test_validate_age_invalid_types(invalid_age):
    with pytest.raises(TypeError):
        validate_age(invalid_age)