import pytest

from uptime_monitor.status import classify


def test_200_is_up():
    assert classify(200) == "up"


def test_redirect_is_up():
    assert classify(301) == "up"


def test_upper_edge_of_up_range():
    assert classify(399) == "up"


def test_lower_edge_of_down_range():
    assert classify(400) == "down"


def test_server_error_is_down():
    assert classify(503) == "down"


@pytest.mark.parametrize("invalid", [99, 600])
def test_invalid_code_raises(invalid):
    with pytest.raises(ValueError):
        classify(invalid)