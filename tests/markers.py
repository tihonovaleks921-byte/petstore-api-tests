"""All test markers in one place.

Each marker is a pytest mark (selectable with `pytest -m <name>`) plus the
Allure labels that go with it, so a test only says *what kind* of test it is:

    from tests.markers import PET, SMOKE, module_marks

    pytestmark = module_marks(PET)          # whole module: /pet tests

    @SMOKE                                  # this test: smoke, critical
    def test_create_pet(...): ...

Markers are registered with pytest from MARKERS below (see the root
conftest.py), so `pytest --markers` lists them with their descriptions and
--strict-markers rejects any marker that is not described here.
Test files must not use pytest.mark.<name> or allure.severity directly.
"""
from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar

import allure
import pytest
from _pytest.mark import MarkDecorator

F = TypeVar("F", bound=Callable)


@dataclass(frozen=True)
class Marker:
    name: str
    description: str
    severity: allure.severity_level | None = None
    feature: str | None = None

    @property
    def marks(self) -> list[MarkDecorator]:
        """pytest mark + Allure labels, for `pytestmark`.
        Built on use, not at import: this module is imported by the root
        conftest before allure-pytest is active, and its labels would be empty."""
        marks = [getattr(pytest.mark, self.name)]
        if self.severity is not None:
            marks.append(allure.severity(self.severity))
        if self.feature is not None:
            marks.append(allure.feature(self.feature))
        return marks

    def __call__(self, func: F) -> F:
        """Use as a decorator on a single test."""
        for mark in self.marks:
            func = mark(func)
        return func


# ---------- test type: exactly one per test ----------

SMOKE = Marker(
    "smoke",
    "critical-path check: run on every commit, a failure blocks release "
    "(Allure severity: critical)",
    severity=allure.severity_level.CRITICAL,
)
REGRESSION = Marker(
    "regression",
    "full functional coverage of an endpoint beyond the critical path "
    "(Allure severity: normal)",
    severity=allure.severity_level.NORMAL,
)
NEGATIVE = Marker(
    "negative",
    "invalid input and error handling: 4xx answers, missing objects, broken bodies "
    "(Allure severity: minor)",
    severity=allure.severity_level.MINOR,
)

# ---------- API area: one per test module ----------

PET = Marker("pet", "/pet endpoints: create, read, update, delete, find by status",
             feature="Pet")
STORE = Marker("store", "/store endpoints: inventory and orders",
               feature="Store")
USER = Marker("user", "/user endpoints: users, bulk creation, login and logout",
              feature="User")

MARKERS: tuple[Marker, ...] = (SMOKE, REGRESSION, NEGATIVE, PET, STORE, USER)


def module_marks(*markers: Marker, story: str | None = None) -> list[MarkDecorator]:
    """Build `pytestmark` for a test module, optionally with an Allure story."""
    marks = [mark for marker in markers for mark in marker.marks]
    if story:
        marks.append(allure.story(story))
    return marks
