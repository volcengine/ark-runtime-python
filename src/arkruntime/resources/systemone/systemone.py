# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# License text: https://github.com/volcengine/ark-runtime-python/blob/main/LICENSE

from __future__ import annotations

import httpx

from ..._base_client import make_request_options
from ..._compat import cached_property
from ..._resource import AsyncAPIResource, SyncAPIResource
from ..._response import (
    async_to_raw_response_wrapper,
    to_raw_response_wrapper,
)
from ..._types import Body, Headers, Query

# AUTOGEN-START create-imports
from ...types.systemone.model_id_param import ModelIDParam
from ...types.systemone.questions_param import QuestionsParam
from ...types.systemone.state_param import StateParam
from ...types.systemone.system_one_response import SystemOneResponse

# AUTOGEN-END create-imports

__all__ = [
    "SystemOne",
    "AsyncSystemOne",
    "SystemOneWithRawResponse",
    "AsyncSystemOneWithRawResponse",
]


class SystemOne(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> SystemOneWithRawResponse:
        return SystemOneWithRawResponse(self)

    def evaluate(
        self,
        *,
        # AUTOGEN-START create-kwargs
        model: ModelIDParam,
        state: StateParam,
        questions: QuestionsParam,
        # AUTOGEN-END create-kwargs
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> SystemOneResponse:
        """Evaluate questions; pass the beta header through extra_headers."""
        return self._post(
            "/systemone",
            # state/questions are JSON values: preserve explicit null map entries.
            body={
                # AUTOGEN-START create-body
                "model": model,
                "state": state,
                "questions": questions,
                # AUTOGEN-END create-body
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=SystemOneResponse,
        )


class AsyncSystemOne(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncSystemOneWithRawResponse:
        return AsyncSystemOneWithRawResponse(self)

    async def evaluate(
        self,
        *,
        # AUTOGEN-START create-kwargs
        model: ModelIDParam,
        state: StateParam,
        questions: QuestionsParam,
        # AUTOGEN-END create-kwargs
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> SystemOneResponse:
        """Evaluate questions; pass the beta header through extra_headers."""
        return await self._post(
            "/systemone",
            # state/questions are JSON values: preserve explicit null map entries.
            body={
                # AUTOGEN-START create-body
                "model": model,
                "state": state,
                "questions": questions,
                # AUTOGEN-END create-body
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=SystemOneResponse,
        )


class SystemOneWithRawResponse:
    def __init__(self, systemone: SystemOne) -> None:
        self._systemone = systemone

        self.evaluate = to_raw_response_wrapper(
            systemone.evaluate,
        )


class AsyncSystemOneWithRawResponse:
    def __init__(self, systemone: AsyncSystemOne) -> None:
        self._systemone = systemone

        self.evaluate = async_to_raw_response_wrapper(
            systemone.evaluate,
        )
