import allure
import pytest

from data.factories import build_user
from models import ApiResponse, User
from utils.assertions import assert_status, parse_as

pytestmark = [pytest.mark.user, allure.feature("User")]


@allure.story("Create")
@pytest.mark.smoke
def test_create_user(user_api, cleanup):
    user = build_user()
    cleanup.append(lambda: user_api.delete(user.username))

    response = user_api.create(user)

    assert_status(response, 200)
    assert parse_as(response, ApiResponse).message == str(user.id)


@allure.story("Create")
@pytest.mark.regression
@pytest.mark.parametrize("method", ["create_with_list", "create_with_array"])
def test_create_users_in_bulk(user_api, cleanup, wait, method):
    users = [build_user() for _ in range(3)]
    for u in users:
        cleanup.append(lambda name=u.username: user_api.delete(name))

    response = getattr(user_api, method)(users)

    assert_status(response, 200)
    for u in users:
        got = parse_as(wait(lambda name=u.username: user_api.get(name), 200), User)
        assert got.id == u.id


@allure.story("Read")
@pytest.mark.smoke
def test_get_user_by_username(user_api, created_user, wait):
    response = wait(lambda: user_api.get(created_user.username), 200)

    assert_status(response, 200)
    assert parse_as(response, User) == created_user


@allure.story("Update")
@pytest.mark.regression
def test_update_user(user_api, created_user, wait_for):
    updated = created_user.model_copy(update={"first_name": "Updated", "email": "updated@example.com"})

    response = user_api.update(created_user.username, updated)

    assert_status(response, 200)
    read_back = wait_for(
        lambda: user_api.get(created_user.username),
        lambda r: r.status_code == 200 and r.json().get("firstName") == "Updated",
    )
    assert_status(read_back, 200)
    assert parse_as(read_back, User) == updated


@allure.story("Delete")
@pytest.mark.regression
def test_delete_user(user_api, created_user, wait):
    response = wait(lambda: user_api.delete(created_user.username), 200)

    assert_status(response, 200)
    assert parse_as(response, ApiResponse).message == created_user.username
    assert_status(wait(lambda: user_api.get(created_user.username), 404), 404)


@allure.story("Session")
@pytest.mark.smoke
def test_login_returns_session_and_rate_limit_headers(user_api, created_user):
    response = user_api.login(created_user.username, created_user.password)

    assert_status(response, 200)
    assert parse_as(response, ApiResponse).message.startswith("logged in user session:")
    assert "X-Rate-Limit" in response.headers
    assert "X-Expires-After" in response.headers


@allure.story("Session")
@pytest.mark.regression
def test_logout(user_api):
    response = user_api.logout()

    assert_status(response, 200)
    assert parse_as(response, ApiResponse).message == "ok"


@allure.story("Negative")
@pytest.mark.negative
def test_get_nonexistent_user_returns_404(user_api):
    response = user_api.get(f"no_such_user_{build_user().id}")

    assert_status(response, 404)
    assert parse_as(response, ApiResponse).message == "User not found"


@allure.story("Negative")
@pytest.mark.negative
def test_delete_nonexistent_user_returns_404(user_api):
    assert_status(user_api.delete(f"no_such_user_{build_user().id}"), 404)
