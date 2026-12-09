# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0

import asyncio
import json

import httpx
import pytest

from arkruntime import Ark, AsyncArk
from arkruntime._exceptions import ArkBadRequestError

REQUEST = json.loads(
    r"""{"model":"test-model","state":"hello","questions":{"q":{"type":"noul"},"c":{"type":"choice","criteria":{"":null,"no":{"reason":"no"}}},"s":{"type":"score","criteria":["low",{"level":1}]}}}"""
)
RESPONSE = json.loads(
    r"""{"id":"request-test","model":"test-model","answers":{"q":{"type":"noul","noul":0},"c":{"type":"choice","choice":"","probabilities":{"":1,"no":0},"confidence":1},"s":{"type":"score","score":0.5,"probabilities":{"0":0.5,"1":0.5},"confidence":0,"legend":{"0":"low","1":{"level":1}}}},"usage":{"input_tokens":7,"output_tokens":0,"input_tokens_details":{"cached_tokens":4,"text_tokens":5,"image_tokens":2,"audio_tokens":0,"future_detail":1},"future_counter":3}}"""
)
STATES = [
    "hello",
    {},
    [],
    ["one", "two"],
    [{"file_id": "INV-1", "amount": 49, "extra": None}],
    [{"type": "image", "image_url": "data:image/png;base64,AQID", "detail": "low"}],
    [{"type": "video", "video_url": "https://example.com/video.mp4", "fps": 0.2}],
    [{"type": "audio", "file_id": "file-test"}],
]


@pytest.mark.parametrize("version", ["v1", "v3"])
@pytest.mark.parametrize("state", STATES)
def test_systemone_wire(version, state):
    payload = {**REQUEST, "state": state}

    def handle(request):
        assert request.method == "POST"
        assert request.url.path == f"/api/{version}/systemone"
        assert request.headers["ark-beta-systemone-api"] == "true"
        assert request.headers["authorization"] == "Bearer placeholder"
        assert json.loads(request.content) == payload
        return httpx.Response(200, json=RESPONSE, headers={"X-Request-Id": "request-test"})

    with Ark(
        api_key="placeholder",
        base_url=f"https://example.com/api/{version}",
        http_client=httpx.Client(transport=httpx.MockTransport(handle)),
    ) as client:
        raw = client.systemone.with_raw_response.evaluate(**payload, extra_headers={"ark-beta-systemone-api": "true"})
        assert raw.headers["X-Request-Id"] == "request-test"
        result = raw.parse()
        assert result.model_dump(exclude_unset=True) == RESPONSE
        assert result.id == raw.headers["X-Request-Id"]
        details = result.usage.input_tokens_details
        assert (details.cached_tokens, details.text_tokens, details.image_tokens, details.audio_tokens) == (4, 5, 2, 0)


def test_async_systemone_wire():
    async def run():
        def handle(request):
            assert request.url.path == "/api/v3/systemone"
            assert request.headers["ark-beta-systemone-api"] == "true"
            assert json.loads(request.content) == REQUEST
            return httpx.Response(200, json=RESPONSE, headers={"X-Request-Id": "request-async"})

        async with AsyncArk(
            api_key="placeholder",
            base_url="https://example.com/api/v3",
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(handle)),
        ) as client:
            raw = await client.systemone.with_raw_response.evaluate(
                **REQUEST, extra_headers={"ark-beta-systemone-api": "true"}
            )
            assert raw.headers["X-Request-Id"] == "request-async"
            result = await raw.parse()
            assert result.model_dump(exclude_unset=True) == RESPONSE

    asyncio.run(run())


@pytest.mark.parametrize(
    "code, param",
    [
        ("InvalidParameter", 'questions["q"].criteria'),
        # Input content moderation blocks the whole request body.
        ("InputTextSensitiveContentDetected", "body"),
    ],
)
def test_systemone_400_is_not_retried(code, param):
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(
            400,
            json={
                "error": {
                    "code": code,
                    "message": "rejected. Request id: error-request",
                    "param": param,
                    "type": "BadRequest",
                }
            },
            headers={"X-Request-Id": "error-request"},
        )

    with Ark(api_key="placeholder", http_client=httpx.Client(transport=httpx.MockTransport(handle))) as client:
        with pytest.raises(ArkBadRequestError) as caught:
            client.systemone.evaluate(**REQUEST)
        assert caught.value.status_code == 400
        assert caught.value.code == code
        assert caught.value.param == param
        assert caught.value.response.headers["X-Request-Id"] == "error-request"
    assert len(calls) == 1


@pytest.mark.parametrize("async_client", [False, True])
def test_systemone_error_request_ids(async_client):
    # The shared error contract keeps the client request ID; the server ID stays on the response.
    def handle(request):
        assert request.headers["X-Client-Request-Id"] == "client-request"
        return httpx.Response(
            400,
            json={"error": {"code": "InvalidParameter", "message": "invalid model"}},
            headers={"X-Request-Id": "server-request"},
        )

    async def run():
        async with AsyncArk(
            api_key="placeholder", http_client=httpx.AsyncClient(transport=httpx.MockTransport(handle))
        ) as client:
            await client.systemone.evaluate(**REQUEST, extra_headers={"X-Client-Request-Id": "client-request"})

    with pytest.raises(ArkBadRequestError) as caught:
        if async_client:
            asyncio.run(run())
        else:
            with Ark(api_key="placeholder", http_client=httpx.Client(transport=httpx.MockTransport(handle))) as client:
                client.systemone.evaluate(**REQUEST, extra_headers={"X-Client-Request-Id": "client-request"})
    assert caught.value.request_id == "client-request"
    assert caught.value.response.headers["X-Request-Id"] == "server-request"
