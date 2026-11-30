# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import List, Optional

import httpx

from ..._base_client import make_request_options
from ..._resource import AsyncAPIResource, SyncAPIResource
from ..._types import NOT_GIVEN, Body, Headers, NotGiven, Query
from ..._utils import async_with_sts_token, with_sts_token
from ...types.audio_generation.audio_config_param import AudioConfigParam
from ...types.audio_generation.audio_generation_response import AudioGenerationResponse
from ...types.audio_generation.content_param import ContentParam
from ...types.audio_generation.dubbing_config_param import DubbingConfigParam
from ...types.audio_generation.include import Include
from ...types.audio_generation.output_format import OutputFormat

__all__ = ["AudioGeneration", "AsyncAudioGeneration"]

_PATH = "/contents/generations"


class AudioGeneration(SyncAPIResource):
    @with_sts_token
    def create(
        self,
        *,
        model: str,
        content: List[ContentParam],
        dubbing_config: Optional[DubbingConfigParam] | NotGiven = NOT_GIVEN,
        output_format: Optional[OutputFormat] | NotGiven = NOT_GIVEN,
        audio_config: Optional[AudioConfigParam] | NotGiven = NOT_GIVEN,
        include: Optional[List[Include]] | NotGiven = NOT_GIVEN,
        watermark: Optional[bool] | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> AudioGenerationResponse:
        """Generate reference audio, separate audio, or dub a video.

        This endpoint returns a complete JSON response, not a task or SSE stream.
        Omitted optional arguments are not sent; explicit None is sent as null.
        Scene-specific parameter validation is performed by the server.
        """
        return self._post(
            _PATH,
            # RequestOptions removes NOT_GIVEN while preserving explicit nulls,
            # including nested nulls. maybe_transform would discard those nulls.
            body={
                "model": model,
                "content": content,
                "dubbing_config": dubbing_config,
                "output_format": output_format,
                "audio_config": audio_config,
                "include": include,
                "watermark": watermark,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=AudioGenerationResponse,
        )


class AsyncAudioGeneration(AsyncAPIResource):
    @async_with_sts_token
    async def create(
        self,
        *,
        model: str,
        content: List[ContentParam],
        dubbing_config: Optional[DubbingConfigParam] | NotGiven = NOT_GIVEN,
        output_format: Optional[OutputFormat] | NotGiven = NOT_GIVEN,
        audio_config: Optional[AudioConfigParam] | NotGiven = NOT_GIVEN,
        include: Optional[List[Include]] | NotGiven = NOT_GIVEN,
        watermark: Optional[bool] | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> AudioGenerationResponse:
        """Asynchronously call the non-streaming audio generation endpoint.

        Omitted optional arguments are not sent; explicit None is sent as null.
        Scene-specific parameter validation is performed by the server.
        """
        return await self._post(
            _PATH,
            body={
                "model": model,
                "content": content,
                "dubbing_config": dubbing_config,
                "output_format": output_format,
                "audio_config": audio_config,
                "include": include,
                "watermark": watermark,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=AudioGenerationResponse,
        )
