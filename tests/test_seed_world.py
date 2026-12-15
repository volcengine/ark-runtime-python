# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0

import json
from unittest import IsolatedAsyncioTestCase, TestCase

import httpx
from pydantic import ValidationError

from arkruntime import Ark, AsyncArk
from arkruntime._constants import CLIENT_REQUEST_HEADER
from arkruntime._exceptions import ArkConflictError, ArkNotFoundError
from arkruntime.resources import AsyncSeedWorld, SeedWorld
from arkruntime.types.seed_world import (
    CreateSeedWorldResponse,
    CreateSeedWorldSessionResponse,
    GetSeedWorldResponse,
    GetSeedWorldSessionResponse,
)

_BASE_URL = "https://seed-world.example.test/custom/api/v3"
_API_KEY = "seed-world-sdk-test"
_MODEL = "ep-seed-world"
_WORLD_ID = "world/1"
_SESSION_ID = "session/1"
_WORLD_PATH = "/seed_world/worlds"
_SESSION_PATH = "/seed_world/sessions"
_TEXT = {"type": "text", "text": "Explore a garden"}
_IMAGE = {"type": "image_url", "role": "first_frame", "image_url": {"url": "https://example.test/garden.png"}}
_WORLD = {"world_id": _WORLD_ID, "model": _MODEL, "status": "succeeded", "created_at": 100, "updated_at": 200}
_SESSION_OPTIONS = {"resolution": "720p", "max_duration": 60, "watermark": False}
_SESSION_CREATED = {
    "session_id": _SESSION_ID,
    "connection_config": {"app_id": "app", "room_id": "room", "user_id": "user"},
    "connection_token": {"value": "mock-rtc-token", "expires_at": 200},
    **_SESSION_OPTIONS,
}
_SESSION = {
    "session_id": _SESSION_ID,
    "world_id": _WORLD_ID,
    "status": "pending",
    "content": {},
    "usage": None,
    "model": _MODEL,
    "ratio": "16:9",
    "created_at": 100,
    **_SESSION_OPTIONS,
}


def _check_client(client, resource_type):
    assert "seed_world" not in vars(client)
    resource = client.seed_world
    assert isinstance(resource, resource_type)
    assert resource is client.seed_world
    for name in ("worlds", "sessions"):
        assert name not in vars(resource)
        assert getattr(resource, name) is getattr(resource, name)


def _check_calls(client):
    seed_world = client.seed_world
    assert seed_world.sessions is not client.sessions
    yield seed_world.worlds.create, (), {"model": _MODEL, "content": [_TEXT, _IMAGE]}
    yield seed_world.worlds.get, (_WORLD_ID,), {}
    yield seed_world.worlds.delete, (_WORLD_ID,), {}
    yield seed_world.sessions.create, (), {"world_id": _WORLD_ID, "watermark": False, "resolution": None}
    yield seed_world.sessions.get, (_SESSION_ID,), {}


def _exchanges():
    return [
        (
            "POST",
            _WORLD_PATH,
            {"model": _MODEL, "content": [_TEXT, _IMAGE]},
            [],
            CreateSeedWorldResponse,
            {"world_id": _WORLD_ID},
        ),
        ("GET", _WORLD_PATH + "/world%2F1", None, [], GetSeedWorldResponse, _WORLD),
        ("DELETE", _WORLD_PATH + "/world%2F1", None, [], type(None), None),
        (
            "POST",
            _SESSION_PATH,
            {"world_id": _WORLD_ID, "watermark": False, "resolution": None},
            [],
            CreateSeedWorldSessionResponse,
            _SESSION_CREATED,
        ),
        ("GET", _SESSION_PATH + "/session%2F1", None, [], GetSeedWorldSessionResponse, _SESSION),
    ]


class MockSeedWorld:
    def __init__(self):
        self.exchanges = iter(_exchanges())
        self.transport = httpx.MockTransport(self.respond)
        self.calls = 0

    def respond(self, request):
        method, path, body, query, self.result_type, self.payload = next(self.exchanges)
        assert request.method == method
        assert request.url.host == "seed-world.example.test"
        assert request.url.raw_path.split(b"?")[0] == ("/custom/api/v3" + path).encode()
        assert request.headers["Authorization"] == f"Bearer {_API_KEY}"
        assert request.headers["X-Ark-Meta-Model-Id"] == _MODEL
        assert request.headers[CLIENT_REQUEST_HEADER]
        assert request.extensions["timeout"]["read"] == 12
        assert sorted(request.url.params.multi_items()) == sorted(query)
        if body is None:
            assert request.content == b""
        else:
            assert request.headers["Content-Type"] == "application/json"
            assert json.loads(request.content) == body
        self.calls += 1
        if self.payload is None:
            return httpx.Response(200)
        return httpx.Response(200, json=self.payload)

    def check_result(self, result):
        assert isinstance(result, self.result_type)
        if result is not None:
            assert result.model_dump(mode="json", exclude_unset=True) == self.payload


def _status_response(status, code):
    return httpx.Response(
        status,
        json={"error": {"code": code, "message": "Seed World request failed", "type": "InvalidAction"}},
    )


class TestSeedWorld(TestCase):
    def test_http_contract(self):
        mock = MockSeedWorld()
        with Ark(
            api_key=_API_KEY, base_url=_BASE_URL, http_client=httpx.Client(transport=mock.transport), max_retries=0
        ) as client:
            _check_client(client, SeedWorld)
            for call, args, kwargs in _check_calls(client):
                mock.check_result(call(*args, extra_headers={"X-Ark-Meta-Model-Id": _MODEL}, timeout=12, **kwargs))
        self.assertEqual(mock.calls, 5)

    def test_get_session_requires_ratio(self):
        session = GetSeedWorldSessionResponse.model_validate(_SESSION)
        self.assertEqual(session.ratio, "16:9")
        without_ratio = {k: v for k, v in _SESSION.items() if k != "ratio"}
        with self.assertRaises(ValidationError):
            GetSeedWorldSessionResponse.model_validate(without_ratio)

    def test_errors_keep_status_code_and_request_id(self):
        for status, code, exception, resource in (
            (404, "NotFound", ArkNotFoundError, "sessions"),
            (409, "InvalidAction.RunningSessionDeletion", ArkConflictError, "worlds"),
        ):
            with self.subTest(status=status):
                transport = httpx.MockTransport(lambda request: _status_response(status, code))
                with Ark(api_key=_API_KEY, http_client=httpx.Client(transport=transport), max_retries=0) as client:
                    target = getattr(client.seed_world, resource)
                    operation = target.get if resource == "sessions" else target.delete
                    with self.assertRaises(exception) as caught:
                        operation("seed-world-id", extra_headers={CLIENT_REQUEST_HEADER: "seed-world-error-request"})
                self.assertEqual(caught.exception.status_code, status)
                self.assertEqual(caught.exception.code, code)
                self.assertEqual(caught.exception.request_id, "seed-world-error-request")


class TestAsyncSeedWorld(IsolatedAsyncioTestCase):
    async def test_http_contract(self):
        mock = MockSeedWorld()
        async with AsyncArk(
            api_key=_API_KEY,
            base_url=_BASE_URL,
            http_client=httpx.AsyncClient(transport=mock.transport),
            max_retries=0,
        ) as client:
            _check_client(client, AsyncSeedWorld)
            for call, args, kwargs in _check_calls(client):
                result = await call(*args, extra_headers={"X-Ark-Meta-Model-Id": _MODEL}, timeout=12, **kwargs)
                mock.check_result(result)
        self.assertEqual(mock.calls, 5)

    async def test_delete_error_keeps_status_code_and_request_id(self):
        code = "InvalidAction.RunningSessionDeletion"
        transport = httpx.MockTransport(lambda request: _status_response(409, code))
        async with AsyncArk(
            api_key=_API_KEY, http_client=httpx.AsyncClient(transport=transport), max_retries=0
        ) as client:
            with self.assertRaises(ArkConflictError) as caught:
                await client.seed_world.worlds.delete(
                    _WORLD_ID, extra_headers={CLIENT_REQUEST_HEADER: "seed-world-error-request"}
                )
        self.assertEqual(caught.exception.status_code, 409)
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(caught.exception.request_id, "seed-world-error-request")
