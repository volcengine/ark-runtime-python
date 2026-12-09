# Copyright (c) 2025 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# License text: https://github.com/volcengine/ark-runtime-python/blob/main/LICENSE

from __future__ import annotations

from typing import List, Optional

import httpx
from typing_extensions import Literal

from ..._base_client import make_request_options
from ..._resource import AsyncAPIResource, SyncAPIResource
from ..._types import NOT_GIVEN, Body, Headers, NotGiven, Query
from ..._utils import maybe_transform

# AUTOGEN-START create-imports
from ...types.content_generation.content_generation_task import ContentGenerationTask
from ...types.content_generation.content_item_param import ContentItemParam
from ...types.content_generation.create_content_generation_task_response import CreateContentGenerationTaskResponse
from ...types.content_generation.list_content_generation_tasks_response import ListContentGenerationTasksResponse
from ...types.content_generation.reasoning_effort import ReasoningEffort
from ...types.content_generation.task_status import TaskStatus
from ...types.content_generation.tool_param import ToolParam

# AUTOGEN-END create-imports

__all__ = ["Tasks", "AsyncTasks"]

_BASE = "/contents/generations/tasks"


class Tasks(SyncAPIResource):
    def create(
        self,
        *,
        # AUTOGEN-START create-kwargs
        model: str,
        content: List[ContentItemParam],
        callback_url: Optional[str] | NotGiven = NOT_GIVEN,
        return_last_frame: Optional[bool] | NotGiven = NOT_GIVEN,
        service_tier: Optional[str] | NotGiven = NOT_GIVEN,
        execution_expires_after: Optional[int] | NotGiven = NOT_GIVEN,
        generate_audio: Optional[bool] | NotGiven = NOT_GIVEN,
        camera_fixed: Optional[bool] | NotGiven = NOT_GIVEN,
        watermark: Optional[bool] | NotGiven = NOT_GIVEN,
        seed: Optional[int] | NotGiven = NOT_GIVEN,
        resolution: Optional[str] | NotGiven = NOT_GIVEN,
        ratio: Optional[str] | NotGiven = NOT_GIVEN,
        duration: Optional[int] | NotGiven = NOT_GIVEN,
        frames: Optional[int] | NotGiven = NOT_GIVEN,
        subdivision_level: Optional[str] | NotGiven = NOT_GIVEN,
        file_format: Optional[str] | NotGiven = NOT_GIVEN,
        output_format: Optional[str] | NotGiven = NOT_GIVEN,
        texture: Optional[bool] | NotGiven = NOT_GIVEN,
        geometry_quality: Optional[str] | NotGiven = NOT_GIVEN,
        geometry_detail: Optional[str] | NotGiven = NOT_GIVEN,
        face: Optional[int] | NotGiven = NOT_GIVEN,
        texture_resolution: Optional[str] | NotGiven = NOT_GIVEN,
        preserve_uv: Optional[bool] | NotGiven = NOT_GIVEN,
        priority: Optional[int] | NotGiven = NOT_GIVEN,
        draft: Optional[bool] | NotGiven = NOT_GIVEN,
        optimize_prompt: Optional[bool] | NotGiven = NOT_GIVEN,
        omni_reference_task_type: Optional[str] | NotGiven = NOT_GIVEN,
        tools: Optional[List[ToolParam]] | NotGiven = NOT_GIVEN,
        reasoning_effort: Optional[ReasoningEffort] | NotGiven = NOT_GIVEN,
        human_face_mode: Optional[str] | NotGiven = NOT_GIVEN,
        safety_identifier: Optional[str] | NotGiven = NOT_GIVEN,
        # AUTOGEN-END create-kwargs
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> CreateContentGenerationTaskResponse:
        return self._post(
            _BASE,
            body={
                # AUTOGEN-START create-body
                "model": model,
                "content": content,
                "callback_url": callback_url,
                "return_last_frame": return_last_frame,
                "service_tier": service_tier,
                "execution_expires_after": execution_expires_after,
                "generate_audio": generate_audio,
                "camera_fixed": camera_fixed,
                "watermark": watermark,
                "seed": seed,
                "resolution": resolution,
                "ratio": ratio,
                "duration": duration,
                "frames": frames,
                "subdivision_level": subdivision_level,
                "file_format": file_format,
                "output_format": output_format,
                "texture": texture,
                "geometry_quality": geometry_quality,
                "geometry_detail": geometry_detail,
                "face": face,
                "texture_resolution": texture_resolution,
                "preserve_uv": preserve_uv,
                "priority": priority,
                "draft": draft,
                "optimize_prompt": optimize_prompt,
                "omni_reference_task_type": omni_reference_task_type,
                "tools": tools,
                "reasoning_effort": reasoning_effort,
                "human_face_mode": human_face_mode,
                "safety_identifier": safety_identifier,
                # AUTOGEN-END create-body
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=CreateContentGenerationTaskResponse,
        )

    def get(
        self,
        task_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> ContentGenerationTask:
        return self._get(
            f"{_BASE}/{task_id}",
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=ContentGenerationTask,
        )

    def list(
        self,
        *,
        # AUTOGEN-START list-kwargs
        page_num: Optional[int] = None,
        page_size: Optional[int] = None,
        status: Optional[Literal["queued", "running", "cancelled", "succeeded", "failed", "expired"]] = None,
        task_ids: Optional[List[str]] = None,
        model: Optional[str] = None,
        service_tier: Optional[str] = None,
        endpoint_model: Optional[str] = None,
        statuses: Optional[List[TaskStatus]] = None,
        limit: Optional[int] = None,
        after: Optional[str] = None,
        order: Optional[Literal["asc", "desc"]] = None,
        # AUTOGEN-END list-kwargs
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> ListContentGenerationTasksResponse:
        return self._get(
            _BASE,
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query=maybe_transform(
                    {
                        # AUTOGEN-START list-query
                        "page_num": page_num,
                        "page_size": page_size,
                        "filter.status": status,
                        "filter.task_ids": task_ids,
                        "filter.model": model,
                        "filter.service_tier": service_tier,
                        "model": endpoint_model,
                        "filter.statuses": statuses,
                        "limit": limit,
                        "after": after,
                        "order": order,
                        # AUTOGEN-END list-query
                    },
                    dict,
                ),
            ),
            cast_to=ListContentGenerationTasksResponse,
        )

    def delete(
        self,
        task_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> None:
        self._delete(
            f"{_BASE}/{task_id}",
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=type(None),
        )


class AsyncTasks(AsyncAPIResource):
    async def create(
        self,
        *,
        # AUTOGEN-START create-kwargs
        model: str,
        content: List[ContentItemParam],
        callback_url: Optional[str] | NotGiven = NOT_GIVEN,
        return_last_frame: Optional[bool] | NotGiven = NOT_GIVEN,
        service_tier: Optional[str] | NotGiven = NOT_GIVEN,
        execution_expires_after: Optional[int] | NotGiven = NOT_GIVEN,
        generate_audio: Optional[bool] | NotGiven = NOT_GIVEN,
        camera_fixed: Optional[bool] | NotGiven = NOT_GIVEN,
        watermark: Optional[bool] | NotGiven = NOT_GIVEN,
        seed: Optional[int] | NotGiven = NOT_GIVEN,
        resolution: Optional[str] | NotGiven = NOT_GIVEN,
        ratio: Optional[str] | NotGiven = NOT_GIVEN,
        duration: Optional[int] | NotGiven = NOT_GIVEN,
        frames: Optional[int] | NotGiven = NOT_GIVEN,
        subdivision_level: Optional[str] | NotGiven = NOT_GIVEN,
        file_format: Optional[str] | NotGiven = NOT_GIVEN,
        output_format: Optional[str] | NotGiven = NOT_GIVEN,
        texture: Optional[bool] | NotGiven = NOT_GIVEN,
        geometry_quality: Optional[str] | NotGiven = NOT_GIVEN,
        geometry_detail: Optional[str] | NotGiven = NOT_GIVEN,
        face: Optional[int] | NotGiven = NOT_GIVEN,
        texture_resolution: Optional[str] | NotGiven = NOT_GIVEN,
        preserve_uv: Optional[bool] | NotGiven = NOT_GIVEN,
        priority: Optional[int] | NotGiven = NOT_GIVEN,
        draft: Optional[bool] | NotGiven = NOT_GIVEN,
        optimize_prompt: Optional[bool] | NotGiven = NOT_GIVEN,
        omni_reference_task_type: Optional[str] | NotGiven = NOT_GIVEN,
        tools: Optional[List[ToolParam]] | NotGiven = NOT_GIVEN,
        reasoning_effort: Optional[ReasoningEffort] | NotGiven = NOT_GIVEN,
        human_face_mode: Optional[str] | NotGiven = NOT_GIVEN,
        safety_identifier: Optional[str] | NotGiven = NOT_GIVEN,
        # AUTOGEN-END create-kwargs
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> CreateContentGenerationTaskResponse:
        return await self._post(
            _BASE,
            body={
                # AUTOGEN-START create-body
                "model": model,
                "content": content,
                "callback_url": callback_url,
                "return_last_frame": return_last_frame,
                "service_tier": service_tier,
                "execution_expires_after": execution_expires_after,
                "generate_audio": generate_audio,
                "camera_fixed": camera_fixed,
                "watermark": watermark,
                "seed": seed,
                "resolution": resolution,
                "ratio": ratio,
                "duration": duration,
                "frames": frames,
                "subdivision_level": subdivision_level,
                "file_format": file_format,
                "output_format": output_format,
                "texture": texture,
                "geometry_quality": geometry_quality,
                "geometry_detail": geometry_detail,
                "face": face,
                "texture_resolution": texture_resolution,
                "preserve_uv": preserve_uv,
                "priority": priority,
                "draft": draft,
                "optimize_prompt": optimize_prompt,
                "omni_reference_task_type": omni_reference_task_type,
                "tools": tools,
                "reasoning_effort": reasoning_effort,
                "human_face_mode": human_face_mode,
                "safety_identifier": safety_identifier,
                # AUTOGEN-END create-body
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=CreateContentGenerationTaskResponse,
        )

    async def get(
        self,
        task_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> ContentGenerationTask:
        return await self._get(
            f"{_BASE}/{task_id}",
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=ContentGenerationTask,
        )

    async def list(
        self,
        *,
        # AUTOGEN-START list-kwargs
        page_num: Optional[int] = None,
        page_size: Optional[int] = None,
        status: Optional[Literal["queued", "running", "cancelled", "succeeded", "failed", "expired"]] = None,
        task_ids: Optional[List[str]] = None,
        model: Optional[str] = None,
        service_tier: Optional[str] = None,
        endpoint_model: Optional[str] = None,
        statuses: Optional[List[TaskStatus]] = None,
        limit: Optional[int] = None,
        after: Optional[str] = None,
        order: Optional[Literal["asc", "desc"]] = None,
        # AUTOGEN-END list-kwargs
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> ListContentGenerationTasksResponse:
        return await self._get(
            _BASE,
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query=maybe_transform(
                    {
                        # AUTOGEN-START list-query
                        "page_num": page_num,
                        "page_size": page_size,
                        "filter.status": status,
                        "filter.task_ids": task_ids,
                        "filter.model": model,
                        "filter.service_tier": service_tier,
                        "model": endpoint_model,
                        "filter.statuses": statuses,
                        "limit": limit,
                        "after": after,
                        "order": order,
                        # AUTOGEN-END list-query
                    },
                    dict,
                ),
            ),
            cast_to=ListContentGenerationTasksResponse,
        )

    async def delete(
        self,
        task_id: str,
        *,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> None:
        await self._delete(
            f"{_BASE}/{task_id}",
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=type(None),
        )
