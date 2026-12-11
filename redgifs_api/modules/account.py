"""Private, request-scoped transport for RedGIFs account reads."""
import asyncio
import json
from collections.abc import Mapping
from copy import copy
from http.cookiejar import CookieJar

from base_api import BaseCore, LoginFailed
from curl_cffi.requests import Cookies

from .consts import API_URL, BASE_URL

AUTH_HOST = "auth2.redgifs.com"
TOKEN_PATH = "/oauth2/token"
# Public OAuth client identifier used by the RedGIFs web app.
CLIENT_ID = "e06c34dac7654821bcb37e0393b54350"
SessionCookies = CookieJar | Mapping[str, str]


class AccountReader:
    def __init__(self, core: BaseCore, cookies: SessionCookies):
        self.core = core
        self.configuration = core.configuration
        self._cookies = Cookies()
        self._token = None
        self._lock = asyncio.Lock()
        if isinstance(cookies, CookieJar):
            for cookie in cookies:
                if (cookie.name == "refresh_token" and cookie.domain.lstrip(".") == AUTH_HOST
                        and cookie.path in {"/", TOKEN_PATH} and not cookie.is_expired()):
                    self._cookies.jar.set_cookie(copy(cookie))
        elif isinstance(cookies, Mapping) and cookies.get("refresh_token"):
            self._cookies.set("refresh_token", cookies["refresh_token"], domain=AUTH_HOST,
                              path=TOKEN_PATH, secure=True)
        if not self._cookies:
            raise LoginFailed("Import cookies from a signed-in RedGIFs browser session.")

    def copy_cookies(self) -> CookieJar:
        jar = CookieJar()
        for cookie in self._cookies.jar:
            jar.set_cookie(copy(cookie))
        return jar

    def clear(self):
        self._cookies.clear()
        self._token = None

    async def _request(self, method, url, **kwargs):
        self.core.initialize_session()
        await self.core.enforce_delay()
        return await self.core.session.request(method, url, allow_redirects=False,
                                               discard_cookies=True, **kwargs)

    async def _authenticate(self):
        async with self._lock:
            if self._token is None:
                if not self._cookies:
                    raise LoginFailed("The RedGIFs session was cleared.")
                response = await self._request(
                    "POST", f"https://{AUTH_HOST}{TOKEN_PATH}", cookies=self.copy_cookies(),
                    data={"client_id": CLIENT_ID, "grant_type": "refresh_token"},
                    headers={"Origin": BASE_URL},
                )
                if response.status_code in {400, 401, 403}:
                    raise LoginFailed("RedGIFs rejected the browser session. Sign in again.")
                response.raise_for_status()
                token = response.json().get("id_token")
                if not token or not self._cookies:
                    raise LoginFailed("RedGIFs did not establish an account session.")
                for cookie in response.cookies.jar:
                    if cookie.name == "refresh_token" and cookie.domain.lstrip(".") == AUTH_HOST:
                        self._cookies.clear()
                        self._cookies.jar.set_cookie(copy(cookie))
                self._token = token
            return self._token

    async def fetch_text(self, url, *, method="GET", refresh=False):
        if not url.startswith(API_URL + "/") or method.upper() != "GET":
            raise ValueError("Account listings require a RedGIFs API GET request")
        for attempt in range(2):
            token = await self._authenticate()
            response = await self._request("GET", url, headers={
                "Authorization": f"Bearer {token}", "Referer": BASE_URL + "/",
            })
            if response.status_code != 401:
                response.raise_for_status()
                return response.text
            if self._token == token:
                self._token = None
        raise LoginFailed("RedGIFs rejected the account session.")

    async def get(self, path, **kwargs):
        return json.loads(await self.fetch_text(API_URL + "/" + path.lstrip("/"), **kwargs))
