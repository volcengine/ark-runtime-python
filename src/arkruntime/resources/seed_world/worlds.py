# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import List
from urllib.parse import quote

import httpx

from ..._base_client import make_request_options
from ..._resource import AsyncAPIResource, SyncAPIResource
from ..._types import NOT_GIVEN, Body, Headers, NotGiven, Query
from ...types.seed_world import (
    CreateSeedWorldResponse,
    GetSeedWorldResponse,
    SeedWorldInputContentParam,
    SeedWorldPerspective,
)

_PATH = "/seed_world/worlds"


class Worlds(SyncAPIResource):
    def create(
        self,
        *,
        model: str,
        content: List[SeedWorldInputContentParam],
        perspective: SeedWorldPerspective | None | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> CreateSeedWorldResponse:
        """Start building a World. Wait for it to succeed before creating a Session."""
        return self._post(
            _PATH,
            body={"model": model, "content": content, "perspective": perspective},
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=CreateSeedWorldResponse,
        )

    def get(
        self,
        world_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> GetSeedWorldResponse:
        return self._get(
            f"{_PATH}/{quote(world_id, safe='')}",
            options=make_request_options(extra_headers=extra_headers, extra_query=extra_query, timeout=timeout),
            cast_to=GetSeedWorldResponse,
        )

    def delete(
        self,
        world_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> None:
        self._delete(
            f"{_PATH}/{quote(world_id, safe='')}",
            options={
                "body": b"",
                **make_request_options(extra_headers=extra_headers, extra_query=extra_query, timeout=timeout),
            },
            cast_to=type(None),
        )


class AsyncWorlds(AsyncAPIResource):
    async def create(
        self,
        *,
        model: str,
        content: List[SeedWorldInputContentParam],
        perspective: SeedWorldPerspective | None | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> CreateSeedWorldResponse:
        """Start building a World. Wait for it to succeed before creating a Session."""
        return await self._post(
            _PATH,
            body={"model": model, "content": content, "perspective": perspective},
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=CreateSeedWorldResponse,
        )

    async def get(
        self,
        world_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> GetSeedWorldResponse:
        return await self._get(
            f"{_PATH}/{quote(world_id, safe='')}",
            options=make_request_options(extra_headers=extra_headers, extra_query=extra_query, timeout=timeout),
            cast_to=GetSeedWorldResponse,
        )

    async def delete(
        self,
        world_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> None:
        await self._delete(
            f"{_PATH}/{quote(world_id, safe='')}",
            options={
                "body": b"",
                **make_request_options(extra_headers=extra_headers, extra_query=extra_query, timeout=timeout),
            },
            cast_to=type(None),
        )
