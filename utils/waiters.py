"""The public demo server runs several instances without shared storage, so an
object written by one request is sometimes not visible to the next one for a
few seconds. These helpers poll instead of failing on the first stale answer."""
import logging
import time
from typing import Callable

import requests

logger = logging.getLogger("waiter")


def wait_until(
    call: Callable[[], requests.Response],
    condition: Callable[[requests.Response], bool],
    timeout: float,
    interval: float = 0.5,
) -> requests.Response:
    """Repeat `call` until `condition(response)` is true or `timeout` runs out.
    Returns the last response, so the test's own assertion reports the failure."""
    deadline = time.monotonic() + timeout
    attempt = 1
    response = call()
    while not condition(response) and time.monotonic() < deadline:
        logger.warning("Attempt %d: condition not met (status %s), retrying",
                       attempt, response.status_code)
        time.sleep(interval)
        attempt += 1
        response = call()
    return response


def wait_for_status(
    call: Callable[[], requests.Response],
    expected: int,
    timeout: float,
    interval: float = 0.5,
) -> requests.Response:
    return wait_until(call, lambda r: r.status_code == expected, timeout, interval)
