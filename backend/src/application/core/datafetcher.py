DATA_GOV_API_VERSION: str = "v2"
DATA_GOV_API_KEY_HEADER: str = "x-api-key"
DATA_GOV_INIT_DOWNLOAD_PATH = "/v1/public/api/datasets/{dataset_id}/initiate-download"
DATA_GOV_POLL_DOWNLOAD_PATH = "/v1/public/api/datasets/{dataset_id}/poll-download"

# DATA.GOV.SG Dataset ids
RESALE_2015_2016_ID = "d_ea9ed51da2787afaf8e51f827c304208"
RESALE_2017_ONWARDS_ID = "d_8b84c4ee58e3cfc0ece0d773c8ca6abc"
HDB_PROPERTY_INFO_ID = "d_17f5382f26140b1fdae0ba2ef6239d2f"
HDB_EXISTING_BUILDING_ID = "d_16b157c52ed637edd6ba1232e026258d"
LTA_MRT_EXIT_ID = "d_b39d3a0871985372d7e1637193335da5"
NEA_MARKET_FOOD_CENTRE_ID = "d_a57a245b3cf3ec76ad36d55393a16e97"
NEA_SUPERMARKET_LICENCES_ID = "d_11edd0117280c5776651d7891114c88c"
MOE_SCHOOL_DIRECTORY_ID = "d_688b934f82c1059ed0a6993d2a829089"
ECDA_ACTIVE_CENTRES_ID = "d_696c994c50745b079b3684f0e90ffc53"
ECDA_CENTRE_SERVICES_ID = "d_44cfe12f2858ae503a093dfc075a28be"
PRIVATE_EDUCATION_INSTITUTIONS_ID = "d_563451336616abdf5b2c36472c2afd8b"

ONEMAP_TOKEN_TTL_SECONDS: int = 259200
ONEMAP_AUTH_PATH: str = "/api/auth/post/getToken"

RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}
USER_AGENT = "hdbeeprice/0.1 (contact@hdbeeprice.acidmyke.link)"


from asyncio import Lock, sleep
from time import monotonic
from typing import Any, Literal, Self

from aiolimiter import AsyncLimiter
from httpx2 import (
    AsyncClient,
    HTTPStatusError,
    QueryParams,
    Response,
    Timeout,
    TransportError,
)
from pydantic import BaseModel, ConfigDict

from application.core.settings.datasource import datasource_settings


class BaseHTTPClient:
    def __init__(
        self,
        base_url: str,
        *,
        headers: dict[str, str] | None = None,
        client: AsyncClient | None = None,
        rate_limiter: AsyncLimiter | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self._owns_client = client is None

        headers = headers or {}
        headers["User-agent"] = USER_AGENT

        self.client = client or AsyncClient(
            base_url=self.base_url,
            timeout=Timeout(datasource_settings.HTTP_TIMEOUT_SECONDS),
            headers=headers,
        )

        self.rate_limiter = rate_limiter

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def close(self) -> None:
        if self._owns_client:
            await self.client.aclose()

    def _get_retry_delay(self, response: Response | None, attempt: int) -> float:
        if response is not None and response.status_code == 429:
            retry_after = response.headers.get("Retry-After")
            if retry_after:
                try:
                    return float(retry_after)
                except ValueError:
                    pass
        return datasource_settings.HTTP_RETRY_DELAY_SECONDS * (2 ** (attempt - 1))

    async def request(
        self, method: str, path: str, *, retry: bool = True, **kwargs: object
    ) -> Response:
        max_attempts = datasource_settings.HTTP_MAX_ATTEMPTS if retry else 1

        for attempt in range(1, max_attempts + 1):
            try:
                if self.rate_limiter:
                    await self.rate_limiter.acquire()
                response = await self.client.request(method, path, **kwargs)  # type: ignore

                if (
                    response.status_code in RETRYABLE_STATUS_CODES
                    and attempt < max_attempts
                ):
                    retry_after = response.headers.get("Retry-After")
                    await sleep(
                        float(retry_after)
                        if retry_after and retry_after.isdigit()
                        else datasource_settings.HTTP_RETRY_DELAY_SECONDS
                    )
                    continue

                response.raise_for_status()
                return response

            except TransportError:
                if attempt >= max_attempts:
                    raise

                await sleep(datasource_settings.HTTP_RETRY_DELAY_SECONDS)

            except HTTPStatusError as exc:
                if (
                    exc.response.status_code not in RETRYABLE_STATUS_CODES
                    or attempt >= max_attempts
                ):
                    raise
                await sleep(datasource_settings.HTTP_RETRY_DELAY_SECONDS)

        raise Exception("Impossible code")

    async def get(self, path: str, **kwargs: object) -> Response:
        return await self.request("GET", path, **kwargs)  # type: ignore

    async def post(self, path: str, **kwargs: object) -> Response:
        return await self.request("POST", path, **kwargs)  # type: ignore


class DataGovClient(BaseHTTPClient):
    def __init__(self, client: AsyncClient | None = None) -> None:
        super().__init__(
            base_url=datasource_settings.DATA_GOV_API_BASE,
            client=client,
            headers=self._build_default_headers(),
            rate_limiter=AsyncLimiter(4, 10),
        )

    @staticmethod
    def _build_default_headers() -> dict[str, str]:
        if not datasource_settings.is_data_gov_configured:
            return {}
        return {DATA_GOV_API_KEY_HEADER: datasource_settings.data_gov_api_key}

    async def initiate_download(self, dataset_id: str) -> Any:
        path = DATA_GOV_INIT_DOWNLOAD_PATH.format(dataset_id=dataset_id)

        response = await self.get(path)
        return response.json()

    async def poll_download(self, dataset_id: str) -> Any:
        path = DATA_GOV_POLL_DOWNLOAD_PATH.format(dataset_id=dataset_id)
        max_attempts = datasource_settings.DATA_GOV_POLL_MAX_ATTEMPTS
        for attempt in range(1, max_attempts + 1):
            response = await self.get(path)
            result = response.json()

            data = result.get("data", {})
            status = data.get("status")

            if status in {"FAILED", "ERROR"}:
                raise Exception(f"Dataset download failed: {dataset_id}")

            if status in {"READY", "DOWNLOAD_SUCCESS"}:
                return result

            if attempt < max_attempts:
                await sleep(datasource_settings.DATA_GOV_POLL_INTERVAL_SECONDS)

        raise Exception(f"Max poll attempt: {dataset_id}")

    async def get_download_url(self, dataset_id: str) -> str:
        init_result = await self.initiate_download(dataset_id)
        download_url = init_result.get("data", {}).get("url")

        if not download_url:
            result = await self.poll_download(dataset_id)
            download_url = result.get("data", {}).get("url")

        if not download_url:
            raise Exception(f"Missing download URL for dataset: {dataset_id}")

        return download_url

    async def download_dataset(self, dataset_id: str) -> bytes:
        download_url = await self.get_download_url(dataset_id)
        response = await self.get(download_url)
        return response.content


class OneMapElasticSearchResponseResult(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    SEARCHVAL: str
    BLK_NO: str | None = None
    ROAD_NAME: str | None = None
    BUILDING: str | None = None
    ADDRESS: str | None = None
    POSTAL: str | None = None
    X: float | None = None
    Y: float | None = None
    LATITUDE: float | None = None
    LONGITUDE: float | None = None


class OneMapElasticSearchResponse(BaseModel):
    found: int
    totalNumPages: int
    pageNum: int
    results: list[OneMapElasticSearchResponseResult]


class OneMapClient(BaseHTTPClient):
    def __init__(self, client: AsyncClient | None = None) -> None:
        super().__init__(
            base_url=datasource_settings.ONEMAP_API_BASE,
            client=client,
            rate_limiter=AsyncLimiter(250, 60),
        )

        if datasource_settings.ONEMAP_API_PRESET_TOKEN:
            self._access_token: str | None = datasource_settings.ONEMAP_API_PRESET_TOKEN
            self._token_expires_at = monotonic() + 3600
            self._last_token_req_at = 0.0
        else:
            self._access_token = None
            self._token_expires_at = 0.0
            self._last_token_req_at = 0.0
        self._token_lock = Lock()

    async def authenticate(self) -> str:
        async with self._token_lock:
            if self._access_token and monotonic() < self._token_expires_at:
                return self._access_token

            email, password = datasource_settings.onemap_credentials
            payload = {"email": email, "password": password}
            response = await super().request("POST", ONEMAP_AUTH_PATH, json=payload)

            result = response.json()
            token = result.get("access_token")

            if not token:
                raise Exception(f"OneMap authentication failed: {result}")

            self._access_token = token
            self._last_token_req_at = monotonic()
            self._token_expires_at = monotonic() + ONEMAP_TOKEN_TTL_SECONDS - 60
            return token

    async def request(self, method: str, path: str, **kwargs: Any) -> Response:
        for attempt in range(2):
            headers = kwargs.pop("headers", {})
            if not datasource_settings.ONEMAP_API_HAS_TOKEN_GATEWAY:
                token = await self.authenticate()
                headers["Authorization"] = token

            try:
                return await super().request(method, path, headers=headers, **kwargs)
            except HTTPStatusError as exc:
                seconds_since_last_token = monotonic() - self._last_token_req_at
                if (
                    exc.response.status_code not in (401, 403)
                    or seconds_since_last_token < 3600
                    or datasource_settings.ONEMAP_API_HAS_TOKEN_GATEWAY
                ):
                    raise
            except:
                raise
        raise Exception("Impossible code")

    async def get(self, path: str, **kwargs: Any) -> Response:
        return await self.request("GET", path, **kwargs)

    async def post(self, path: str, **kwargs: Any) -> Response:
        return await self.request("POST", path, **kwargs)

    async def elastic_search(
        self,
        *,
        search_val: str,
        return_geom: Literal["Y", "N"],
        get_addr_details: Literal["Y", "N"],
        page_num: int | None = None,
    ) -> OneMapElasticSearchResponse:
        params = QueryParams(
            searchVal=search_val,
            returnGeom=return_geom,
            getAddrDetails=get_addr_details,
            pageNum=page_num,
        )
        res = await self.get("/api/common/elastic/search", params=params)
        return OneMapElasticSearchResponse.model_validate(res.json())
