"""Thin wrapper over requests.Session: base URL, default headers, timeouts,
request/response logging and Allure attachments."""
import json
import logging
from typing import Any

import allure
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger("http")

MAX_LOGGED_BODY = 2000


def _pretty(body: Any) -> str:
    if body is None:
        return ""
    if isinstance(body, (bytes, bytearray)):
        body = body.decode("utf-8", errors="replace")
    if isinstance(body, str):
        try:
            return json.dumps(json.loads(body), indent=2, ensure_ascii=False)
        except ValueError:
            return body
    return json.dumps(body, indent=2, ensure_ascii=False, default=str)


class HttpClient:
    def __init__(self, base_url: str, timeout: float, headers: dict[str, str] | None = None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json", **(headers or {})})
        # Retry only on network errors and gateway failures, never on 4xx:
        # functional errors must reach the test unchanged.
        retry = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=(502, 503, 504),
            allowed_methods=None,
            raise_on_status=False,
        )
        self.session.mount("https://", HTTPAdapter(max_retries=retry))
        self.session.mount("http://", HTTPAdapter(max_retries=retry))

    def request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        url = f"{self.base_url}/{path.lstrip('/')}"
        kwargs.setdefault("timeout", self.timeout)
        step_name = f"{method} {path}"
        with allure.step(step_name):
            response = self.session.request(method, url, **kwargs)
            self._log(response)
        return response

    def get(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("PUT", path, **kwargs)

    def delete(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("DELETE", path, **kwargs)

    def close(self) -> None:
        self.session.close()

    @staticmethod
    def _log(response: requests.Response) -> None:
        req = response.request
        req_body = _pretty(req.body)
        resp_body = _pretty(response.text)
        elapsed_ms = int(response.elapsed.total_seconds() * 1000)

        logger.info("%s %s -> %s (%d ms)", req.method, req.url, response.status_code, elapsed_ms)
        if req_body:
            logger.debug("Request body:\n%s", req_body[:MAX_LOGGED_BODY])
        if resp_body:
            logger.debug("Response body:\n%s", resp_body[:MAX_LOGGED_BODY])

        allure.attach(_as_curl(req), name="request (curl)", attachment_type=allure.attachment_type.TEXT)
        if req_body:
            allure.attach(req_body, name="request body", attachment_type=_attachment_type(req_body))
        allure.attach(
            f"{response.status_code} {response.reason} ({elapsed_ms} ms)\n\n"
            + "\n".join(f"{k}: {v}" for k, v in response.headers.items()),
            name=f"response {response.status_code}",
            attachment_type=allure.attachment_type.TEXT,
        )
        if resp_body:
            allure.attach(resp_body, name="response body", attachment_type=_attachment_type(resp_body))


def _attachment_type(body: str):
    return allure.attachment_type.JSON if body.lstrip().startswith(("{", "[")) else allure.attachment_type.TEXT


def _as_curl(req: requests.PreparedRequest) -> str:
    """Reproducible curl command for the request, as shown in the Allure report."""
    skip = {"User-Agent", "Accept-Encoding", "Connection", "Content-Length"}
    parts = [f"curl -X {req.method} '{req.url}'"]
    parts += [f"-H '{k}: {v}'" for k, v in req.headers.items() if k not in skip]
    if req.body:
        body = req.body.decode("utf-8", errors="replace") if isinstance(req.body, bytes) else req.body
        parts.append("-d '" + body.replace("'", "'\\''") + "'")
    return " \\\n  ".join(parts)
