# Copyright (c) 2025 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# License text: https://github.com/volcengine/ark-runtime-python/blob/main/LICENSE

from __future__ import annotations

from typing import List, Optional, Union

import httpx

from ..._base_client import make_request_options
from ..._resource import AsyncAPIResource, SyncAPIResource
from ..._streaming import AsyncStream, Stream
from ..._types import NOT_GIVEN, Body, Headers, NotGiven, Query

# AUTOGEN-START create-imports
from ...types.images.background import Background
from ...types.images.image_generation_response import ImageGenerationResponse
from ...types.images.image_generation_stream_event import ImageGenerationStreamEvent
from ...types.images.layer_decomposition_options_param import LayerDecompositionOptionsParam
from ...types.images.optimize_prompt_options_param import OptimizePromptOptionsParam
from ...types.images.output_format import OutputFormat
from ...types.images.response_format import ResponseFormat
from ...types.images.sequential_image_generation_mode import SequentialImageGenerationMode
from ...types.images.sequential_image_generation_options_param import SequentialImageGenerationOptionsParam
from ...types.images.tool_param import ToolParam

# AUTOGEN-END create-imports

__all__ = ["Images", "AsyncImages"]

_PATH = "/images/generations"


class Images(SyncAPIResource):
    def generate(
        self,
        *,
        # AUTOGEN-START create-kwargs
        model: str,
        safety_identifier: Optional[str] | NotGiven = NOT_GIVEN,
        prompt: Optional[str] | NotGiven = NOT_GIVEN,
        image: Optional[Union[str, List[str]]] | NotGiven = NOT_GIVEN,
        stream: Optional[bool] | NotGiven = NOT_GIVEN,
        response_format: Optional[ResponseFormat] | NotGiven = NOT_GIVEN,
        seed: Optional[int] | NotGiven = NOT_GIVEN,
        guidance_scale: Optional[float] | NotGiven = NOT_GIVEN,
        image_guidance_scale: Optional[float] | NotGiven = NOT_GIVEN,
        size: Optional[str] | NotGiven = NOT_GIVEN,
        watermark: Optional[bool] | NotGiven = NOT_GIVEN,
        sequential_image_generation: Optional[SequentialImageGenerationMode] | NotGiven = NOT_GIVEN,
        sequential_image_generation_options: Optional[SequentialImageGenerationOptionsParam] | NotGiven = NOT_GIVEN,
        optimize_prompt_options: Optional[OptimizePromptOptionsParam] | NotGiven = NOT_GIVEN,
        tools: Optional[List[ToolParam]] | NotGiven = NOT_GIVEN,
        output_format: Optional[OutputFormat] | NotGiven = NOT_GIVEN,
        background: Optional[Background] | NotGiven = NOT_GIVEN,
        layer_decomposition: Optional[bool] | NotGiven = NOT_GIVEN,
        layer_decomposition_options: Optional[LayerDecompositionOptionsParam] | NotGiven = NOT_GIVEN,
        # AUTOGEN-END create-kwargs
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> ImageGenerationResponse | Stream[ImageGenerationStreamEvent]:
        return self._post(
            _PATH,
            body={
                # AUTOGEN-START create-body
                "model": model,
                "safety_identifier": safety_identifier,
                "prompt": prompt,
                "image": image,
                "stream": stream,
                "response_format": response_format,
                "seed": seed,
                "guidance_scale": guidance_scale,
                "image_guidance_scale": image_guidance_scale,
                "size": size,
                "watermark": watermark,
                "sequential_image_generation": sequential_image_generation,
                "sequential_image_generation_options": sequential_image_generation_options,
                "optimize_prompt_options": optimize_prompt_options,
                "tools": tools,
                "output_format": output_format,
                "background": background,
                "layer_decomposition": layer_decomposition,
                "layer_decomposition_options": layer_decomposition_options,
                # AUTOGEN-END create-body
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=ImageGenerationResponse,
            stream=stream or False,
            stream_cls=Stream[ImageGenerationStreamEvent],
        )


class AsyncImages(AsyncAPIResource):
    async def generate(
        self,
        *,
        # AUTOGEN-START create-kwargs
        model: str,
        safety_identifier: Optional[str] | NotGiven = NOT_GIVEN,
        prompt: Optional[str] | NotGiven = NOT_GIVEN,
        image: Optional[Union[str, List[str]]] | NotGiven = NOT_GIVEN,
        stream: Optional[bool] | NotGiven = NOT_GIVEN,
        response_format: Optional[ResponseFormat] | NotGiven = NOT_GIVEN,
        seed: Optional[int] | NotGiven = NOT_GIVEN,
        guidance_scale: Optional[float] | NotGiven = NOT_GIVEN,
        image_guidance_scale: Optional[float] | NotGiven = NOT_GIVEN,
        size: Optional[str] | NotGiven = NOT_GIVEN,
        watermark: Optional[bool] | NotGiven = NOT_GIVEN,
        sequential_image_generation: Optional[SequentialImageGenerationMode] | NotGiven = NOT_GIVEN,
        sequential_image_generation_options: Optional[SequentialImageGenerationOptionsParam] | NotGiven = NOT_GIVEN,
        optimize_prompt_options: Optional[OptimizePromptOptionsParam] | NotGiven = NOT_GIVEN,
        tools: Optional[List[ToolParam]] | NotGiven = NOT_GIVEN,
        output_format: Optional[OutputFormat] | NotGiven = NOT_GIVEN,
        background: Optional[Background] | NotGiven = NOT_GIVEN,
        layer_decomposition: Optional[bool] | NotGiven = NOT_GIVEN,
        layer_decomposition_options: Optional[LayerDecompositionOptionsParam] | NotGiven = NOT_GIVEN,
        # AUTOGEN-END create-kwargs
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> ImageGenerationResponse | AsyncStream[ImageGenerationStreamEvent]:
        return await self._post(
            _PATH,
            body={
                # AUTOGEN-START create-body
                "model": model,
                "safety_identifier": safety_identifier,
                "prompt": prompt,
                "image": image,
                "stream": stream,
                "response_format": response_format,
                "seed": seed,
                "guidance_scale": guidance_scale,
                "image_guidance_scale": image_guidance_scale,
                "size": size,
                "watermark": watermark,
                "sequential_image_generation": sequential_image_generation,
                "sequential_image_generation_options": sequential_image_generation_options,
                "optimize_prompt_options": optimize_prompt_options,
                "tools": tools,
                "output_format": output_format,
                "background": background,
                "layer_decomposition": layer_decomposition,
                "layer_decomposition_options": layer_decomposition_options,
                # AUTOGEN-END create-body
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=ImageGenerationResponse,
            stream=stream or False,
            stream_cls=AsyncStream[ImageGenerationStreamEvent],
        )
