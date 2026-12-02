from unittest.mock import patch
import user_service


def test_get_user_age_minor():
    with patch("user_service.fetch_user_age_from_api", return_value=17) as mock_fetch:
        result = user_service.get_user_age(101)
        assert result == "minor"
        mock_fetch.assert_called_once_with(101)


def test_get_user_age_adult():
    with patch("user_service.fetch_user_age_from_api", return_value=18) as mock_fetch:
        result = user_service.get_user_age(102)
        assert result == "adult"
        mock_fetch.assert_called_once_with(102)