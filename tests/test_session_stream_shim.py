import json
from importlib.metadata import version

import httpx
import pytest
from pydantic import TypeAdapter

from arkruntime import Ark, AsyncArk
from arkruntime._constants import CLIENT_REQUEST_HEADER
from arkruntime.resources.sessions.session_events import _decode_stream_frame
from arkruntime.types.session import (
    ManagedAgentsAgentCustomToolUseEvent,
    ManagedAgentsAgentMessagePreview,
    ManagedAgentsAgentThinkingPreview,
    ManagedAgentsDeltaEvent,
    ManagedAgentsStartEvent,
    ManagedAgentsStreamPreviewEvent,
    ManagedAgentsUnknownSessionEvent,
)
from arkruntime.types.session.managed_agents_delta_event import (
    ManagedAgentsDeltaEvent as GeneratedManagedAgentsDeltaEvent,
)
from arkruntime.types.session.managed_agents_start_event import (
    ManagedAgentsStartEvent as GeneratedManagedAgentsStartEvent,
)


def _assert_stream_headers(request: httpx.Request) -> None:
    assert request.headers["Accept"] == "text/event-stream"
    assert request.headers["Authorization"] == "Bearer placeholder"
    assert request.headers["X-Ark-Env"] == "lane-test"
    assert request.headers["X-Maas-Env"] == "multiagent"
    assert request.headers["User-Agent"] == "ark-runtime-python/" + version("arkruntime")
    assert request.headers[CLIENT_REQUEST_HEADER]


def test_session_stream_propagates_sdk_default_headers() -> None:
    requests = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, text="data: [DONE]\n\n")

    with Ark(
        api_key="placeholder",
        http_client=httpx.Client(transport=httpx.MockTransport(handle)),
    ) as client:
        client._custom_headers.update({"X-Ark-Env": "lane-test", "X-Maas-Env": "multiagent"})
        assert list(client.sessions.events.stream("session-1")) == []

    assert len(requests) == 1
    _assert_stream_headers(requests[0])


@pytest.mark.asyncio
async def test_async_session_stream_propagates_sdk_default_headers() -> None:
    requests = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, text="data: [DONE]\n\n")

    async with AsyncArk(
        api_key="placeholder",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(handle)),
    ) as client:
        client._custom_headers.update({"X-Ark-Env": "lane-test", "X-Maas-Env": "multiagent"})
        assert [frame async for frame in client.sessions.events.stream("session-1")] == []

    assert len(requests) == 1
    _assert_stream_headers(requests[0])


def test_session_stream_decodes_child_custom_tool_use_event() -> None:
    payload = {
        "type": "agent.custom_tool_use",
        "id": "event-1",
        "processed_at": "2026-10-11T00:00:00Z",
        "session_thread_id": "thread-child",
        "custom_tool_use_id": "call-1",
        "name": "submit",
        "input": {"text": "hello"},
    }

    frame = _decode_stream_frame("", json.dumps(payload))
    event = frame.data

    assert frame.type == "agent.custom_tool_use"
    assert isinstance(event, ManagedAgentsAgentCustomToolUseEvent)
    assert event.id == "event-1"
    assert event.custom_tool_use_id == "call-1"
    assert event.session_thread_id == "thread-child"
    assert event.name == "submit"
    assert event.input == {"text": "hello"}


def test_session_stream_forwards_event_deltas_query() -> None:
    requests = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, text="data: [DONE]\n\n")

    with Ark(
        api_key="placeholder",
        http_client=httpx.Client(transport=httpx.MockTransport(handle)),
    ) as client:
        assert list(client.sessions.events.stream("session-1", event_deltas=["agent.message", "agent.thinking"])) == []
        assert list(client.sessions.events.stream("session-1", event_deltas=[])) == []

    assert requests[0].url.params.get_list("event_deltas") == ["agent.message", "agent.thinking"]
    assert requests[1].url.params.get_list("event_deltas") == []


@pytest.mark.asyncio
async def test_async_session_stream_forwards_event_deltas_query() -> None:
    requests = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, text="data: [DONE]\n\n")

    async with AsyncArk(
        api_key="placeholder",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(handle)),
    ) as client:
        assert [
            frame
            async for frame in client.sessions.events.stream(
                "session-1", event_deltas=["agent.message", "agent.thinking"]
            )
        ] == []

    assert requests[0].url.params.get_list("event_deltas") == ["agent.message", "agent.thinking"]


def test_session_stream_decodes_preview_frames() -> None:
    start_msg_frame = _decode_stream_frame(
        "event_start",
        json.dumps({"type": "event_start", "event": {"type": "agent.message", "id": "sevt-1"}}),
    )
    assert start_msg_frame.type == "event_start"
    assert isinstance(start_msg_frame.data, ManagedAgentsStartEvent)
    assert isinstance(start_msg_frame.data.event, ManagedAgentsAgentMessagePreview)
    assert start_msg_frame.data.event.id == "sevt-1"

    start_thinking_frame = _decode_stream_frame(
        "event_start",
        json.dumps({"type": "event_start", "event": {"type": "agent.thinking", "id": "sevt-2"}}),
    )
    assert isinstance(start_thinking_frame.data, ManagedAgentsStartEvent)
    assert isinstance(start_thinking_frame.data.event, ManagedAgentsAgentThinkingPreview)
    assert start_thinking_frame.data.event.id == "sevt-2"

    delta_frame = _decode_stream_frame(
        "event_delta",
        json.dumps(
            {
                "type": "event_delta",
                "event_id": "sevt-1",
                "delta": {"type": "content_delta", "index": 1, "content": {"type": "text", "text": "hello"}},
            }
        ),
    )
    assert delta_frame.type == "event_delta"
    assert isinstance(delta_frame.data, ManagedAgentsDeltaEvent)
    assert delta_frame.data.event_id == "sevt-1"
    assert delta_frame.data.delta.index == 1
    assert delta_frame.data.delta.content.text == "hello"

    delta_no_index = _decode_stream_frame(
        "event_delta",
        json.dumps(
            {
                "type": "event_delta",
                "event_id": "sevt-1",
                "delta": {"type": "content_delta", "content": {"type": "text", "text": "hi"}},
            }
        ),
    )
    assert isinstance(delta_no_index.data, ManagedAgentsDeltaEvent)
    assert delta_no_index.data.delta.index is None

    unknown_preview = _decode_stream_frame(
        "event_start",
        json.dumps({"type": "event_start", "event": {"type": "agent.future", "id": "sevt-3"}}),
    )
    assert isinstance(unknown_preview.data, ManagedAgentsUnknownSessionEvent)

    # Canonical generated models must not be shadowed by shim duplicates.
    assert ManagedAgentsStartEvent is GeneratedManagedAgentsStartEvent
    assert ManagedAgentsDeltaEvent is GeneratedManagedAgentsDeltaEvent
    assert start_msg_frame.data.model_dump() == {
        "type": "event_start",
        "event": {"id": "sevt-1", "type": "agent.message"},
    }
    assert start_msg_frame["event"] == "event_start"
    assert json.loads(start_msg_frame["data"]) == {
        "type": "event_start",
        "event": {"id": "sevt-1", "type": "agent.message"},
    }
    adapted = TypeAdapter(ManagedAgentsStreamPreviewEvent).validate_python(
        {"type": "event_start", "event": {"type": "agent.message", "id": "sevt-1"}}
    )
    assert isinstance(adapted, ManagedAgentsStartEvent)
