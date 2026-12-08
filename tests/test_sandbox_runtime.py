# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0

import json
from datetime import datetime
from uuid import uuid4

import httpx
import pytest

from arkruntime import Ark, AsyncArk
from arkruntime.types.session import SandboxBinding


def sandbox_api(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path.endswith("/metrics"):
        if path.endswith("/sandbox_instances/metrics"):
            data = {"sbi-test": {"timestamp": "2026-12-08T06:30:01.125Z"}}
        else:
            data = [{"timestamp": "2026-12-08T14:30:01.125+08:00"}]
        return httpx.Response(200, json={"data": data})

    assert path.endswith("/sessions/s-test")
    if request.method == "GET":
        assert dict(request.url.params) == {"sandbox.sandbox_id": "sbi-test"}
    else:
        assert request.method == "POST"
        assert json.loads(request.content) == {"sandbox": {"sandbox_id": "sbi-test"}, "title": "updated"}
    return httpx.Response(200, json={"id": "s-test"})


def check_timestamps(latest: datetime, history: datetime) -> None:
    assert latest == history == datetime.fromisoformat("2026-12-08T06:30:01.125+00:00")
    assert history.isoformat() == "2026-12-08T14:30:01.125000+08:00"


def test_sync_sandbox_responses_and_session_binding() -> None:
    http = httpx.Client(transport=httpx.MockTransport(sandbox_api))
    with Ark(api_key=uuid4().hex, http_client=http) as sdk:
        latest = sdk.sandbox_metrics.list(ids=["sbi-test"])
        history = sdk.sandbox_metrics.retrieve("sbi-test")
        check_timestamps(latest.data["sbi-test"].timestamp, history.data[0].timestamp)
        assert sdk.sessions.retrieve("s-test", sandbox_id="sbi-test").id == "s-test"
        assert (
            sdk.sessions.update("s-test", sandbox=SandboxBinding(sandbox_id="sbi-test"), title="updated").id == "s-test"
        )


@pytest.mark.asyncio
async def test_async_sandbox_responses_and_session_binding() -> None:
    http = httpx.AsyncClient(transport=httpx.MockTransport(sandbox_api))
    async with AsyncArk(api_key=uuid4().hex, http_client=http) as sdk:
        latest = await sdk.sandbox_metrics.list(ids=["sbi-test"])
        history = await sdk.sandbox_metrics.retrieve("sbi-test")
        check_timestamps(latest.data["sbi-test"].timestamp, history.data[0].timestamp)
        assert (await sdk.sessions.retrieve("s-test", sandbox_id="sbi-test")).id == "s-test"
        assert (await sdk.sessions.update("s-test", sandbox={"sandbox_id": "sbi-test"}, title="updated")).id == "s-test"
