import allure
import pytest

from data.factories import build_user
from models import ApiResponse, User
from tests.markers import NEGATIVE, REGRESSION, SMOKE, USER, module_marks
from utils.assertions import assert_contains, assert_equal, assert_model, assert_starts_with

pytestmark = module_marks(USER)


@allure.story("Create")
@allure.title("Создание пользователя")
@SMOKE
def test_create_user(user_api, cleanup):
    with allure.step("Подготовить пользователя"):
        user = build_user()
        cleanup.append(lambda: user_api.delete(user.username))

    response = user_api.create(user)

    assert_equal(response.status_code, 200, message="Check status code")
    api_response = assert_model(response, ApiResponse, message="Check response matches ApiResponse schema")
    assert_equal(api_response.message, str(user.id), message="Check response message")


@allure.story("Create")
@allure.title("Массовое создание пользователей: {method}")
@REGRESSION
@pytest.mark.parametrize("method", ["create_with_list", "create_with_array"])
def test_create_users_in_bulk(user_api, cleanup, wait, method):
    with allure.step("Подготовить трёх пользователей"):
        users = [build_user() for _ in range(3)]
        for u in users:
            cleanup.append(lambda name=u.username: user_api.delete(name))

    response = getattr(user_api, method)(users)

    assert_equal(response.status_code, 200, message="Check status code")
    for u in users:
        with allure.step(f"Пользователь {u.username} создан"):
            read_back = wait(lambda name=u.username: user_api.get(name), 200)
            assert_equal(read_back.status_code, 200, message="Check status code")
            user = assert_model(read_back, User, message="Check response matches User schema")
            assert_equal(user.id, u.id, message="Check user id")
            assert_equal(user.username, u.username, message="Check username")


@allure.story("Read")
@allure.title("Получение пользователя по username")
@SMOKE
def test_get_user_by_username(user_api, created_user, wait):
    response = wait(lambda: user_api.get(created_user.username), 200)

    assert_equal(response.status_code, 200, message="Check status code")
    actual_user = assert_model(response, User, message="Check response matches User schema")
    assert_equal(actual_user, created_user, message="Check user matches expected")


@allure.story("Update")
@allure.title("Обновление пользователя")
@REGRESSION
def test_update_user(user_api, created_user, wait_for):
    with allure.step("Подготовить изменения: имя и email"):
        updated = created_user.model_copy(update={"first_name": "Updated", "email": "updated@example.com"})

    response = user_api.update(created_user.username, updated)

    assert_equal(response.status_code, 200, message="Check status code")
    with allure.step("Дождаться, пока изменения станут видны при чтении"):
        read_back = wait_for(
            lambda: user_api.get(created_user.username),
            lambda r: r.status_code == 200 and r.json().get("firstName") == "Updated",
        )
    assert_equal(read_back.status_code, 200, message="Check status code")
    actual_user = assert_model(read_back, User, message="Check response matches User schema")
    assert_equal(actual_user, updated, message="Check user matches expected")


@allure.story("Delete")
@allure.title("Удаление пользователя")
@REGRESSION
def test_delete_user(user_api, created_user, wait):
    response = wait(lambda: user_api.delete(created_user.username), 200)

    assert_equal(response.status_code, 200, message="Check status code")
    api_response = assert_model(response, ApiResponse, message="Check response matches ApiResponse schema")
    assert_equal(api_response.message, created_user.username, message="Check response message")

    with allure.step("Убедиться, что пользователь больше не находится"):
        read_back = wait(lambda: user_api.get(created_user.username), 404)
    assert_equal(read_back.status_code, 404, message="Check status code")


@allure.story("Session")
@allure.title("Логин возвращает сессию и заголовки лимитов")
@SMOKE
def test_login_returns_session_and_rate_limit_headers(user_api, created_user):
    response = user_api.login(created_user.username, created_user.password)

    assert_equal(response.status_code, 200, message="Check status code")
    api_response = assert_model(response, ApiResponse, message="Check response matches ApiResponse schema")
    assert_starts_with(api_response.message, "logged in user session:", message="Check response message")
    assert_contains(response.headers, "X-Rate-Limit", message="Check rate limit header")
    assert_contains(response.headers, "X-Expires-After", message="Check session expiry header")


@allure.story("Session")
@allure.title("Логаут")
@REGRESSION
def test_logout(user_api):
    response = user_api.logout()

    assert_equal(response.status_code, 200, message="Check status code")
    api_response = assert_model(response, ApiResponse, message="Check response matches ApiResponse schema")
    assert_equal(api_response.message, "ok", message="Check response message")


@allure.story("Negative")
@allure.title("Запрос несуществующего пользователя возвращает 404")
@NEGATIVE
def test_get_nonexistent_user_returns_404(user_api):
    with allure.step("Взять username, которого нет на сервере"):
        username = f"no_such_user_{build_user().id}"

    response = user_api.get(username)

    assert_equal(response.status_code, 404, message="Check status code")
    api_response = assert_model(response, ApiResponse, message="Check response matches ApiResponse schema")
    assert_equal(api_response.message, "User not found", message="Check response message")


@allure.story("Negative")
@allure.title("Удаление несуществующего пользователя возвращает 404")
@NEGATIVE
def test_delete_nonexistent_user_returns_404(user_api):
    with allure.step("Взять username, которого нет на сервере"):
        username = f"no_such_user_{build_user().id}"

    response = user_api.delete(username)

    assert_equal(response.status_code, 404, message="Check status code")
