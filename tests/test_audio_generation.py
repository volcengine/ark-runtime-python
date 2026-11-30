# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import json
import secrets
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest
import pytest_asyncio

from arkruntime import Ark, AsyncArk
from arkruntime._constants import ARK_APIKEY_PROJECT_NAME, CLIENT_REQUEST_HEADER
from arkruntime._exceptions import ArkAPIError, ArkBadRequestError
from arkruntime.resources import AsyncAudioGeneration, AudioGeneration
from arkruntime.types.audio_generation import (
    AudioGenerationResponse,
    AudioRole,
    Include,
    OutputFormat,
    ResponseAudio,
    ResponseContent,
    TargetLanguage,
    Usage,
    VideoRole,
)

_MODEL = "ep-audio-example"
_TEXT = {"type": "text", "text": "Read this sentence aloud."}
_MINIMAL_RESPONSE = {"id": "audio-generation-example", "model": _MODEL, "created": 1_700_000_000}
_SCENES = [
    pytest.param(
        {
            "model": _MODEL,
            "content": [
                _TEXT,
                {
                    "type": "audio_url",
                    "audio_url": {"url": "https://example.com/reference.wav"},
                    "role": AudioRole.reference_audio,
                },
            ],
            "output_format": OutputFormat.wav,
            "audio_config": {"speech_rate": 0, "loudness_rate": 0, "pitch_rate": 0},
            "watermark": False,
        },
        {
            **_MINIMAL_RESPONSE,
            "output_format": "wav",
            "audio_config": {"speech_rate": 0, "loudness_rate": 0, "pitch_rate": 0},
            "content": {"audios": [{"url": "https://example.com/generated.wav"}]},
            "usage": {"duration_ms": 1500, "final_duration_ms": 1500},
        },
        id="reference",
    ),
    pytest.param(
        {
            "model": _MODEL,
            "content": [
                {"type": "text", "text": "Separate speech and background music."},
                {
                    "type": "audio_url",
                    "audio_url": {"url": "https://example.com/source.wav"},
                    "role": AudioRole.separate_audio,
                },
            ],
            "include": [],
        },
        {
            **_MINIMAL_RESPONSE,
            "content": {
                "audios": [
                    {"url": "https://example.com/speech.wav", "type": "speaker", "description": "Speech"},
                    {"url": "https://example.com/music.wav", "type": "bgm", "description": "Music"},
                ]
            },
            "subtitle": False,
            "usage": {"duration_ms": 4000, "final_duration_ms": 4000},
        },
        id="separation",
    ),
    pytest.param(
        {
            "model": _MODEL,
            "content": [
                {
                    "type": "video_url",
                    "video_url": {"url": "https://example.com/source.mp4"},
                    "role": VideoRole.dubbing_video,
                }
            ],
            "dubbing_config": {
                "target_language": TargetLanguage.en,
                "glossaries": [{"source": "方舟", "target": "Ark"}],
            },
            "include": [Include.video_url, Include.subtitles_srt, Include.subtitles_source_jsonl],
        },
        {
            **_MINIMAL_RESPONSE,
            "dubbing_config": {"target_language": "en"},
            "output_format": "mp3",
            "audio_config": {"sample_rate": 44100},
            "content": {
                "audios": [{"url": "https://example.com/dubbed.mp3"}],
                "video_url": "https://example.com/dubbed.mp4",
                "subtitles": [{"format": "srt", "url": "https://example.com/target.srt"}],
                "subtitles_source": [{"format": "jsonl", "url": "https://example.com/source.jsonl"}],
            },
            "usage": {"duration_ms": 3000, "final_duration_ms": 3100},
        },
        id="dubbing",
    ),
]


@pytest_asyncio.fixture(params=["sync", "async"])
async def harness(request):
    calls = []
    reply = {"status": 200, "json": _MINIMAL_RESPONSE}

    def handle(req: httpx.Request) -> httpx.Response:
        calls.append(req)
        return httpx.Response(reply["status"], json=reply["json"], request=req)

    if request.param == "async":
        client = AsyncArk(
            api_key=secrets.token_urlsafe(24),
            base_url="https://ark.example.com/api/v3",
            max_retries=0,
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(handle)),
        )
    else:
        client = Ark(
            api_key=secrets.token_urlsafe(24),
            base_url="https://ark.example.com/api/v3",
            max_retries=0,
            http_client=httpx.Client(transport=httpx.MockTransport(handle)),
        )
    try:
        yield SimpleNamespace(client=client, calls=calls, reply=reply, api_key=client.api_key)
    finally:
        if isinstance(client, AsyncArk):
            await client.close()
        else:
            client.close()


async def _create(client, **kwargs):
    if isinstance(client, AsyncArk):
        assert isinstance(client.audio_generation, AsyncAudioGeneration)
        return await client.audio_generation.create(**kwargs)
    assert isinstance(client.audio_generation, AudioGeneration)
    return client.audio_generation.create(**kwargs)


@pytest.mark.asyncio
@pytest.mark.parametrize("body,response", _SCENES)
async def test_create_scenes(harness, body, response):
    harness.reply["json"] = response
    result = await _create(harness.client, **body)

    assert len(harness.calls) == 1
    request = harness.calls[0]
    assert request.method == "POST"
    assert str(request.url) == "https://ark.example.com/api/v3/contents/generations"
    assert request.headers["Authorization"] == f"Bearer {harness.api_key}"
    assert request.headers["Content-Type"] == "application/json"
    assert request.headers["Accept"] == "application/json"
    assert request.headers[CLIENT_REQUEST_HEADER]
    assert json.loads(request.content) == body
    assert isinstance(result, AudioGenerationResponse)
    assert isinstance(result.content, ResponseContent)
    assert all(isinstance(audio, ResponseAudio) for audio in result.content.audios)
    assert isinstance(result.usage, Usage)
    assert result.model_dump(mode="json", exclude_unset=True) == response


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "optional",
    [
        {},
        {"dubbing_config": None, "output_format": None, "audio_config": None, "include": None, "watermark": None},
        {"audio_config": {"speech_rate": None, "loudness_rate": 0, "pitch_rate": 0}, "include": [], "watermark": False},
    ],
    ids=["omitted", "explicit-null", "nested-null-false-zero"],
)
async def test_preserves_optional_field_presence(harness, optional):
    body = {"model": _MODEL, "content": [_TEXT], **optional}
    await _create(harness.client, **body)
    assert json.loads(harness.calls[0].content) == body


@pytest.mark.asyncio
async def test_request_options(harness):
    await _create(
        harness.client,
        model=_MODEL,
        content=[_TEXT],
        extra_headers={"X-Audio-Test": "enabled", CLIENT_REQUEST_HEADER: "custom-request-id"},
        extra_query={"test_query": "value"},
        extra_body={"watermark": False, "extension": {"count": 0}},
        timeout=httpx.Timeout(120.0, connect=5.0),
    )
    request = harness.calls[0]
    assert request.url.path == "/api/v3/contents/generations"
    assert dict(request.url.params) == {"test_query": "value"}
    assert request.headers["X-Audio-Test"] == "enabled"
    assert request.headers[CLIENT_REQUEST_HEADER] == "custom-request-id"
    assert request.extensions["timeout"] == {"connect": 5.0, "read": 120.0, "write": 120.0, "pool": 120.0}
    assert json.loads(request.content) == {
        "model": _MODEL,
        "content": [_TEXT],
        "watermark": False,
        "extension": {"count": 0},
    }


@pytest.mark.asyncio
async def test_api_error_keeps_request_id(harness):
    error_body = {
        "code": "InvalidParameter",
        "message": "Unsupported content",
        "param": "content",
        "type": "invalid_request_error",
    }
    harness.reply.update(status=400, json={"error": error_body})
    with pytest.raises(ArkBadRequestError) as exc:
        await _create(
            harness.client,
            model=_MODEL,
            content=[_TEXT],
            extra_headers={CLIENT_REQUEST_HEADER: "audio-error-request-id"},
        )
    assert len(harness.calls) == 1
    assert exc.value.status_code == 400
    assert exc.value.code == "InvalidParameter"
    assert exc.value.param == "content"
    assert exc.value.body == error_body
    assert exc.value.request_id == "audio-error-request-id"
    assert exc.value.response.request.url.path == "/api/v3/contents/generations"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "model,resource_type,headers,project",
    [
        (_MODEL, "endpoint", {}, None),
        ("ep-m-audio-example", "presetendpoint", {ARK_APIKEY_PROJECT_NAME: "test-project"}, "test-project"),
        ("audio-model-example", "presetendpoint", {ARK_APIKEY_PROJECT_NAME: "test-project"}, "test-project"),
    ],
)
async def test_ak_sk_uses_existing_sts_auth(harness, model, resource_type, headers, project):
    client = harness.client
    client.api_key, client.ak, client.sk = None, secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    client._sts_token_manager = Mock()
    sts_token = secrets.token_urlsafe(24)
    client._sts_token_manager.get.return_value = sts_token
    await _create(client, model=model, content=[_TEXT], extra_headers=headers)
    client._sts_token_manager.get.assert_called_once_with(model, resource_type=resource_type, project_name=project)
    assert harness.calls[0].headers["Authorization"] == f"Bearer {sts_token}"
    for key, value in headers.items():
        assert harness.calls[0].headers[key] == value


@pytest.mark.asyncio
async def test_ak_sk_preset_requires_project(harness):
    client = harness.client
    client.api_key, client.ak, client.sk = None, secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    client._sts_token_manager = Mock()
    with pytest.raises(ArkAPIError, match="must set project_name"):
        await _create(client, model="audio-model-example", content=[_TEXT])
    client._sts_token_manager.get.assert_not_called()
    assert harness.calls == []
