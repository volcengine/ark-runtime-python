from __future__ import annotations

from urllib.parse import quote

from ..._base_client import make_request_options
from ..._managed_agents_serialize import dump_body
from ..._resource import AsyncAPIResource, SyncAPIResource
from ..._types import NOT_GIVEN, NotGiven
from ...types import session as models
from ...types.session.session_resource import SessionResource

__all__ = ["SessionResources", "AsyncSessionResources"]


def _prefix(session_id: str) -> str:
    return f"/sessions/{session_id}/resources"


class SessionResources(SyncAPIResource):
    def create(
        self,
        session_id: str,
        *,
        file_id: str,
        type: str = "file",
        mount_path: str | NotGiven = NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> SessionResource:
        if not session_id:
            raise ValueError("session_id is required")
        return self._post(
            _prefix(session_id),
            body=dump_body({"file_id": file_id, "type": type, "mount_path": mount_path}),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=SessionResource,
        )

    def list(
        self,
        session_id: str,
        *,
        limit: int | None = None,
        after: str | None = None,
        extra_headers=None,
        extra_query=None,
        timeout=None,
        extra_body=None,
    ) -> models.ListSessionResourcesResponse:
        if not session_id:
            raise ValueError("session_id is required")
        return self._get(
            f"/sessions/{quote(session_id, safe='')}/resources",
            options=make_request_options(
                extra_query=extra_query,
                timeout=timeout,
                extra_body=extra_body,
                query={k: v for k, v in {"limit": limit, "after": after}.items() if v is not None},
                extra_headers=extra_headers,
            ),
            cast_to=models.ListSessionResourcesResponse,
        )

    def retrieve(
        self,
        session_id: str,
        resource_id: str,
        *,
        extra_headers=None,
        extra_query=None,
        timeout=None,
    ) -> models.SessionResource:
        if not session_id:
            raise ValueError("session_id is required")
        if not resource_id:
            raise ValueError("resource_id is required")
        return self._get(
            f"/sessions/{quote(session_id, safe='')}/resources/{quote(resource_id, safe='')}",
            options=make_request_options(extra_query=extra_query, timeout=timeout, extra_headers=extra_headers),
            cast_to=models.SessionResource,
        )


class AsyncSessionResources(AsyncAPIResource):
    async def create(
        self,
        session_id: str,
        *,
        file_id: str,
        type: str = "file",
        mount_path: str | NotGiven = NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> SessionResource:
        if not session_id:
            raise ValueError("session_id is required")
        return await self._post(
            _prefix(session_id),
            body=dump_body({"file_id": file_id, "type": type, "mount_path": mount_path}),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=SessionResource,
        )

    async def list(
        self,
        session_id: str,
        *,
        limit: int | None = None,
        after: str | None = None,
        extra_headers=None,
        extra_query=None,
        timeout=None,
        extra_body=None,
    ) -> models.ListSessionResourcesResponse:
        if not session_id:
            raise ValueError("session_id is required")
        return await self._get(
            f"/sessions/{quote(session_id, safe='')}/resources",
            options=make_request_options(
                extra_query=extra_query,
                timeout=timeout,
                extra_body=extra_body,
                query={k: v for k, v in {"limit": limit, "after": after}.items() if v is not None},
                extra_headers=extra_headers,
            ),
            cast_to=models.ListSessionResourcesResponse,
        )

    async def retrieve(
        self,
        session_id: str,
        resource_id: str,
        *,
        extra_headers=None,
        extra_query=None,
        timeout=None,
    ) -> models.SessionResource:
        if not session_id:
            raise ValueError("session_id is required")
        if not resource_id:
            raise ValueError("resource_id is required")
        return await self._get(
            f"/sessions/{quote(session_id, safe='')}/resources/{quote(resource_id, safe='')}",
            options=make_request_options(extra_query=extra_query, timeout=timeout, extra_headers=extra_headers),
            cast_to=models.SessionResource,
        )
