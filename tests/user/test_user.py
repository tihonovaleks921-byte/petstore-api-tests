import allure
import pytest

from data.factories import build_user
from models import User
from utils.assertions import (
    check_fields,
    check_headers,
    check_message,
    check_message_starts_with,
    check_model,
    check_models_equal,
    check_status,
)

pytestmark = [pytest.mark.user, allure.feature("User")]


@allure.story("Create")
@allure.title("Создание пользователя")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
def test_create_user(user_api, cleanup):
    with allure.step("Подготовить пользователя"):
        user = build_user()
        cleanup.append(lambda: user_api.delete(user.username))

    response = user_api.create(user)

    check_status(response, 200)
    check_message(response, str(user.id))


@allure.story("Create")
@allure.title("Массовое создание пользователей: {method}")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.regression
@pytest.mark.parametrize("method", ["create_with_list", "create_with_array"])
def test_create_users_in_bulk(user_api, cleanup, wait, method):
    with allure.step("Подготовить трёх пользователей"):
        users = [build_user() for _ in range(3)]
        for u in users:
            cleanup.append(lambda name=u.username: user_api.delete(name))

    response = getattr(user_api, method)(users)

    check_status(response, 200)
    for u in users:
        with allure.step(f"Пользователь {u.username} создан"):
            read_back = wait(lambda name=u.username: user_api.get(name), 200)
            check_status(read_back, 200)
            check_fields(check_model(read_back, User), id=u.id, username=u.username)


@allure.story("Read")
@allure.title("Получение пользователя по username")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
def test_get_user_by_username(user_api, created_user, wait):
    response = wait(lambda: user_api.get(created_user.username), 200)

    check_status(response, 200)
    check_models_equal(check_model(response, User), created_user)


@allure.story("Update")
@allure.title("Обновление пользователя")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.regression
def test_update_user(user_api, created_user, wait_for):
    with allure.step("Подготовить изменения: имя и email"):
        updated = created_user.model_copy(update={"first_name": "Updated", "email": "updated@example.com"})

    response = user_api.update(created_user.username, updated)

    check_status(response, 200)
    with allure.step("Дождаться, пока изменения станут видны при чтении"):
        read_back = wait_for(
            lambda: user_api.get(created_user.username),
            lambda r: r.status_code == 200 and r.json().get("firstName") == "Updated",
        )
    check_status(read_back, 200)
    check_models_equal(check_model(read_back, User), updated)


@allure.story("Delete")
@allure.title("Удаление пользователя")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.regression
def test_delete_user(user_api, created_user, wait):
    response = wait(lambda: user_api.delete(created_user.username), 200)

    check_status(response, 200)
    check_message(response, created_user.username)

    with allure.step("Убедиться, что пользователь больше не находится"):
        read_back = wait(lambda: user_api.get(created_user.username), 404)
    check_status(read_back, 404)


@allure.story("Session")
@allure.title("Логин возвращает сессию и заголовки лимитов")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
def test_login_returns_session_and_rate_limit_headers(user_api, created_user):
    response = user_api.login(created_user.username, created_user.password)

    check_status(response, 200)
    check_message_starts_with(response, "logged in user session:")
    check_headers(response, "X-Rate-Limit", "X-Expires-After")


@allure.story("Session")
@allure.title("Логаут")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.regression
def test_logout(user_api):
    response = user_api.logout()

    check_status(response, 200)
    check_message(response, "ok")


@allure.story("Negative")
@allure.title("Запрос несуществующего пользователя возвращает 404")
@allure.severity(allure.severity_level.MINOR)
@pytest.mark.negative
def test_get_nonexistent_user_returns_404(user_api):
    with allure.step("Взять username, которого нет на сервере"):
        username = f"no_such_user_{build_user().id}"

    response = user_api.get(username)

    check_status(response, 404)
    check_message(response, "User not found")


@allure.story("Negative")
@allure.title("Удаление несуществующего пользователя возвращает 404")
@allure.severity(allure.severity_level.MINOR)
@pytest.mark.negative
def test_delete_nonexistent_user_returns_404(user_api):
    with allure.step("Взять username, которого нет на сервере"):
        username = f"no_such_user_{build_user().id}"

    response = user_api.delete(username)

    check_status(response, 404)
