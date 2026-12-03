DATA_GOV_API_VERSION: str = "v2"
DATA_GOV_API_KEY_HEADER: str = "x-api-key"
DATA_GOV_INIT_DOWNLOAD_PATH = "/v1/public/api/datasets/{dataset_id}/initiate-download"
DATA_GOV_POLL_DOWNLOAD_PATH = "/v1/public/api/datasets/{dataset_id}/poll-download"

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


from asyncio import sleep
from typing import Self

from httpx2 import (
    AsyncClient,
    HTTPStatusError,
    Response,
    Timeout,
    TransportError,
)

from application.core.settings.datasource import datasource_settings


class BaseHTTPClient:
    def __init__(
        self,
        base_url: str,
        *,
        headers: dict[str, str] | None = None,
        client: AsyncClient | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self._owns_client = client is None
        self.client = client or AsyncClient(
            base_url=self.base_url,
            timeout=Timeout(datasource_settings.HTTP_TIMEOUT_SECONDS),
            headers=headers,
        )

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def close(self) -> None:
        if self._owns_client:
            await self.client.aclose()

    async def request(
        self, method: str, path: str, *, retry: bool = True, **kwargs: object
    ) -> Response:
        max_attempts = datasource_settings.HTTP_MAX_ATTEMPTS if retry else 1

        for attempt in range(1, max_attempts + 1):
            try:
                response = await self.client.request(method, path, **kwargs)  # type: ignore

                if (
                    response.status_code in RETRYABLE_STATUS_CODES
                    and attempt < max_attempts
                ):
                    await sleep(datasource_settings.HTTP_RETRY_DELAY_SECONDS)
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
