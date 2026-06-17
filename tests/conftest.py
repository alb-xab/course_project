import pytest


@pytest.fixture(scope="session")
def time_test():
    return "2020-02-20 15:30:00"


@pytest.fixture(scope="session")
def time_period_test() -> list:
    return ["20.02.2020 15:30:00", "01.02.2020 00:00:00"]
