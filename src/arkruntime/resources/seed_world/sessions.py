# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from urllib.parse import quote

import httpx
from typing_extensions import Literal

from ..._base_client import make_request_options
from ..._resource import AsyncAPIResource, SyncAPIResource
from ..._types import NOT_GIVEN, Body, Headers, NotGiven, Query
from ...types.seed_world import CreateSeedWorldSessionResponse, GetSeedWorldSessionResponse

_PATH = "/seed_world/sessions"


class Sessions(SyncAPIResource):
    def create(
        self,
        *,
        world_id: str,
        resolution: Literal["720p"] | None | NotGiven = NOT_GIVEN,
        max_duration: int | None | NotGiven = NOT_GIVEN,
        watermark: bool | None | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> CreateSeedWorldSessionResponse:
        """Create a Session from a succeeded World and return its connection details."""
        return self._post(
            _PATH,
            body={"world_id": world_id, "resolution": resolution, "max_duration": max_duration, "watermark": watermark},
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=CreateSeedWorldSessionResponse,
        )

    def get(
        self,
        session_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> GetSeedWorldSessionResponse:
        return self._get(
            f"{_PATH}/{quote(session_id, safe='')}",
            options=make_request_options(extra_headers=extra_headers, extra_query=extra_query, timeout=timeout),
            cast_to=GetSeedWorldSessionResponse,
        )


class AsyncSessions(AsyncAPIResource):
    async def create(
        self,
        *,
        world_id: str,
        resolution: Literal["720p"] | None | NotGiven = NOT_GIVEN,
        max_duration: int | None | NotGiven = NOT_GIVEN,
        watermark: bool | None | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> CreateSeedWorldSessionResponse:
        """Create a Session from a succeeded World and return its connection details."""
        return await self._post(
            _PATH,
            body={"world_id": world_id, "resolution": resolution, "max_duration": max_duration, "watermark": watermark},
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=CreateSeedWorldSessionResponse,
        )

    async def get(
        self,
        session_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> GetSeedWorldSessionResponse:
        return await self._get(
            f"{_PATH}/{quote(session_id, safe='')}",
            options=make_request_options(extra_headers=extra_headers, extra_query=extra_query, timeout=timeout),
            cast_to=GetSeedWorldSessionResponse,
        )
