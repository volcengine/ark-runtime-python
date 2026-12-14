from __future__ import annotations

import asyncio
import inspect
import json
import random
import time
from contextlib import AsyncExitStack, ExitStack
from typing import Any, AsyncIterator, Awaitable, Callable, Dict, Iterator, List, Optional, Union, cast

import anyio
import httpx
import sniffio

from ..._base_client import make_request_options
from ..._constants import CLIENT_REQUEST_HEADER
from ..._exceptions import ArkAPIStatusError
from ..._managed_agents_serialize import dump_body
from ..._resource import AsyncAPIResource, SyncAPIResource
from ..._types import NOT_GIVEN, NotGiven
from ...types.session.managed_agents_event_params import ManagedAgentsEventParams
from ...types.session.send_session_events_response import SendSessionEventsResponse
from ...types.session.session_stream_shim import (
    ListSessionEventsResponse,
    SessionStreamEvent,
    decode_session_event,
)

__all__ = ["SessionEvents", "AsyncSessionEvents"]


def _raise_for_stream_status(resource: Any, resp: httpx.Response) -> None:
    """Translate a non-2xx SSE-open response into an ``ArkAPIStatusError``.

    The stream methods run their HTTP GET outside the base client's
    ``_request()`` path (so we get access to the raw response body as an
    SSE line iterator), which means ``resp.raise_for_status()`` would leak
    an ``httpx.HTTPStatusError`` to callers — inconsistent with every
    other SDK method that maps 404/401/etc. onto typed
    ``ArkNotFoundError``/``ArkAuthenticationError`` etc. This helper mirrors
    the base client's own error path so a caller catching ``ArkAPIError``
    covers streams too.
    """
    if resp.status_code < 400:
        return
    # Reading the body is safe here — httpx has already headers-only'd this
    # response, and the SSE stream we intended never began, so nothing else
    # will consume it.
    request_id = resp.headers.get(CLIENT_REQUEST_HEADER, "")
    if not resp.is_closed:
        try:
            resp.read()
        except httpx.HTTPError as exc:
            raise resource._client._make_status_error(
                f"Error code: {resp.status_code}", body=None, response=resp, request_id=request_id
            ) from exc
    raise resource._client._make_status_error_from_response(resp, request_id=request_id) from None


async def _araise_for_stream_status(resource: Any, resp: httpx.Response) -> None:
    """Async variant of :func:`_raise_for_stream_status` — same contract,
    only differs in how the response body is drained.
    """
    if resp.status_code < 400:
        return
    request_id = resp.headers.get(CLIENT_REQUEST_HEADER, "")
    if not resp.is_closed:
        try:
            await resp.aread()
        except httpx.HTTPError as exc:
            raise resource._client._make_status_error(
                f"Error code: {resp.status_code}", body=None, response=resp, request_id=request_id
            ) from exc
    raise resource._client._make_status_error_from_response(resp, request_id=request_id) from None


def _peek_event_type(event_name: str, data: str) -> str:
    """Resolve the effective SSE event type.

    The ark-managed-agents stream emits data-only frames (no explicit
    ``event:`` line); the type lives inside the JSON payload under the
    top-level ``type`` field. Prefer the explicit ``event:`` when
    present, otherwise peek the JSON. Non-JSON or type-less payloads
    fall through with an empty string.
    """
    if event_name:
        return event_name
    if not data or not data.startswith("{"):
        return ""
    try:
        obj = json.loads(data)
    except ValueError:
        return ""
    return obj.get("type", "") or "" if isinstance(obj, dict) else ""


def _decode_stream_frame(event_name: str, data: str) -> SessionStreamEvent:
    """Build a SessionStreamEvent from a decoded SSE frame. Runs the
    payload through :func:`decode_session_event` so ``.data`` is a
    concrete typed variant (``ManagedAgentsAgentMessageEvent`` /
    ``ManagedAgentsSpanOutcomeEvaluationEndEvent`` / …), not a raw dict.
    Empty or non-JSON payloads become
    :class:`ManagedAgentsUnknownSessionEvent` so callers can filter by
    ``event.type`` without special-casing malformed frames.
    """
    typ = _peek_event_type(event_name, data)
    typed = decode_session_event(data if data else "")
    if not typ and getattr(typed, "type", ""):
        typ = typed.type
    return SessionStreamEvent(type=typ, data=typed)


class _SessionFrames:
    def __init__(self) -> None:
        self.name = ""
        self.data: List[str] = []
        self.done = False

    def feed(self, line: str) -> Optional[SessionStreamEvent]:
        if line:
            name, _, value = line.partition(":")
            if name == "event":
                self.name = value.lstrip(" ")
            elif name == "data":
                self.data.append(value[1:] if value.startswith(" ") else value)
            return None
        name, self.name = self.name, ""
        data, self.data = self.data, []
        if not data:
            return None
        payload = "\n".join(data)
        if payload.strip() == "[DONE]":
            self.done = True
            return None
        event = _decode_stream_frame(name, payload)
        self.done = event.type == "session.deleted"
        return event


_MAX_RECONNECTS = 3


class _SessionByteStream(httpx.AsyncByteStream):
    """Protect cleanup even when HTTPX closes the stream inside aiter_lines at EOF."""

    def __init__(self, stream: httpx.AsyncByteStream) -> None:
        self.stream = stream

    def __aiter__(self) -> AsyncIterator[bytes]:
        return self.stream.__aiter__()

    async def aclose(self) -> None:
        with anyio.CancelScope(shield=True):
            if sniffio.current_async_library() != "asyncio":
                await self.stream.aclose()
                return
            # Native Task.cancel() bypasses AnyIO's scope. Keep the pool release
            # alive and wait for it before propagating cancellation to the caller.
            cleanup = asyncio.create_task(self.stream.aclose())
            cancelled = None
            while not cleanup.done():
                try:
                    await asyncio.shield(cleanup)
                except asyncio.CancelledError as exc:
                    # Timeouts and application shutdown can cancel the same task.
                    cancelled = exc
            cleanup.result()
            if cancelled is not None:
                raise cancelled


def _check_sse(resp: httpx.Response) -> None:
    media_type = resp.headers.get("content-type", "").partition(";")[0].strip().lower()
    if resp.status_code != 200 or media_type != "text/event-stream":
        raise httpx.RemoteProtocolError(
            f"Expected 200 text/event-stream, got {resp.status_code} {media_type}", request=resp.request
        )


def _retry_after(resource: Any, attempt: int, exc: Union[httpx.TransportError, ArkAPIStatusError]) -> Optional[float]:
    if not attempt or attempt >= _MAX_RECONNECTS:
        raise exc
    if isinstance(exc, ArkAPIStatusError):
        if exc.status_code < 500 and exc.status_code not in (408, 429):
            raise exc
        # Match the normal SDK retry window.
        delay = resource._client._parse_retry_after_header(exc.response.headers)
        if delay is not None and 0 < delay <= 60:
            return delay
    return None


def _backoff(attempt: int) -> float:
    if attempt >= _MAX_RECONNECTS:
        raise ConnectionError(f"session stream disconnected after {_MAX_RECONNECTS} reconnect attempts")
    return random.uniform(0.1, 0.2) * (2**attempt)


def _list_events_query(
    *,
    created_at_gt: Union[str, NotGiven] = NOT_GIVEN,
    created_at_gte: Union[str, NotGiven] = NOT_GIVEN,
    created_at_lt: Union[str, NotGiven] = NOT_GIVEN,
    created_at_lte: Union[str, NotGiven] = NOT_GIVEN,
    limit: Union[int, NotGiven] = NOT_GIVEN,
    order: Union[str, NotGiven] = NOT_GIVEN,
    page: Union[str, NotGiven] = NOT_GIVEN,
    types: Union[List[str], NotGiven] = NOT_GIVEN,
) -> Dict[str, Any]:
    """Assemble the query dict for List Session Events / List Thread Events.

    Field names & wire tags mirror the thrift IDL:
      - created_at[gt|gte|lt|lte] — RFC 3339 window bounds
      - limit / page / order / types — pagination + filter
    """
    q: Dict[str, Any] = {}
    if not isinstance(created_at_gt, NotGiven):
        q["created_at[gt]"] = created_at_gt
    if not isinstance(created_at_gte, NotGiven):
        q["created_at[gte]"] = created_at_gte
    if not isinstance(created_at_lt, NotGiven):
        q["created_at[lt]"] = created_at_lt
    if not isinstance(created_at_lte, NotGiven):
        q["created_at[lte]"] = created_at_lte
    if not isinstance(limit, NotGiven):
        q["limit"] = limit
    if not isinstance(order, NotGiven):
        q["order"] = order
    if not isinstance(page, NotGiven):
        q["page"] = page
    if not isinstance(types, NotGiven):
        q["types"] = types
    return q


class SessionEvents(SyncAPIResource):
    def send(
        self,
        session_id: str,
        *,
        events: List[ManagedAgentsEventParams],
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> SendSessionEventsResponse:
        if not session_id:
            raise ValueError("session_id is required")
        return self._post(
            f"/sessions/{session_id}/events",
            body=dump_body({"events": events}),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=SendSessionEventsResponse,
        )

    def list(
        self,
        session_id: str,
        *,
        created_at_gt: Union[str, NotGiven] = NOT_GIVEN,
        created_at_gte: Union[str, NotGiven] = NOT_GIVEN,
        created_at_lt: Union[str, NotGiven] = NOT_GIVEN,
        created_at_lte: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        order: Union[str, NotGiven] = NOT_GIVEN,
        page: Union[str, NotGiven] = NOT_GIVEN,
        types: Union[List[str], NotGiven] = NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> ListSessionEventsResponse:
        """List historical session events. Returns a
        :class:`ListSessionEventsResponse` whose ``.events`` list holds
        concrete ``ManagedAgents*Event`` instances (dispatched from the
        wire ``type`` discriminator via :func:`decode_session_event`)."""
        if not session_id:
            raise ValueError("session_id is required")
        query = _list_events_query(
            created_at_gt=created_at_gt,
            created_at_gte=created_at_gte,
            created_at_lt=created_at_lt,
            created_at_lte=created_at_lte,
            limit=limit,
            order=order,
            page=page,
            types=types,
        )
        merged_query: Dict[str, Any] = {**query, **(extra_query or {})}
        return self._get(
            f"/sessions/{session_id}/events",
            options=make_request_options(
                extra_headers=extra_headers, extra_query=merged_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=ListSessionEventsResponse,
        )

    def stream(
        self,
        session_id: str,
        *,
        event_deltas: Union[List[str], None] = None,
        auto_reconnect: bool = True,
        on_reconnect: Optional[Callable[[str], None]] = None,
        timeout: Union[float, None] = None,
    ) -> Iterator[SessionStreamEvent]:
        """Open the session's SSE event stream. Yields
        :class:`SessionStreamEvent` for each frame — ``event.type`` gives
        the wire event type (``agent.message`` / ``session.status_idle`` / …)
        and ``event.data`` is a concrete ``ManagedAgents*Event`` instance
        (dispatched via :func:`decode_session_event`). Caller iterates the
        returned generator; the underlying HTTP connection closes when
        the generator is exhausted or GC'd.

        Pass ``event_deltas`` to opt into best-effort streamed previews:
        whitelisted event types (``agent.message`` / ``agent.thinking``)
        then emit ``event_start`` / ``event_delta`` frames, decoded as
        :class:`~arkruntime.types.session.ManagedAgentsStartEvent`
        /
        :class:`~arkruntime.types.session.ManagedAgentsDeltaEvent`.

        Reconnect by default after drain, EOF or transport failure. On success
        on_reconnect(last_event_id) runs before new events (empty ID if none).
        The SDK does not replay missed events. Set ``auto_reconnect=False``
        if your application handles reconnection or expects iteration to
        stop at EOF. A ``[DONE]`` frame or ``session.deleted`` event always
        ends the stream, even when reconnection is enabled.
        """
        if not session_id:
            raise ValueError("session_id is required")
        client = self._client._client  # httpx.Client
        base = str(self._client._base_url).rstrip("/")
        url = f"{base}/sessions/{session_id}/events/stream"
        stream_kwargs: Dict[str, Any] = {"timeout": timeout}
        if event_deltas:
            stream_kwargs["params"] = [("event_deltas", name) for name in event_deltas]
        attempt = 0
        last_id = ""
        retry_after = None
        while True:
            if attempt:
                time.sleep(retry_after or _backoff(attempt - 1))
                retry_after = None
            headers = {**self._client.default_headers(), "Accept": "text/event-stream"}
            with ExitStack() as stack:
                try:
                    resp = stack.enter_context(client.stream("GET", url, headers=headers, **stream_kwargs))
                    _raise_for_stream_status(self, resp)
                    _check_sse(resp)
                except (httpx.TransportError, ArkAPIStatusError) as exc:
                    retry_after = _retry_after(self, attempt, exc)
                    attempt += 1
                    continue
                if attempt and on_reconnect is not None:
                    on_reconnect(last_id)
                frames = _SessionFrames()
                try:
                    for line in resp.iter_lines():
                        if line == ": heartbeat":
                            attempt = 0
                        if auto_reconnect and line.strip() == ": server draining, reconnect":
                            break
                        event = frames.feed(line)
                        if event is not None:
                            attempt = 0
                            last_id = getattr(event.data, "id", "") or last_id
                            yield event
                        if frames.done:
                            return
                except httpx.TransportError:
                    if not auto_reconnect or attempt >= _MAX_RECONNECTS:
                        raise
            if not auto_reconnect:
                return
            attempt += 1


class AsyncSessionEvents(AsyncAPIResource):
    async def send(
        self,
        session_id: str,
        *,
        events: List[ManagedAgentsEventParams],
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> SendSessionEventsResponse:
        if not session_id:
            raise ValueError("session_id is required")
        return await self._post(
            f"/sessions/{session_id}/events",
            body=dump_body({"events": events}),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=SendSessionEventsResponse,
        )

    async def list(
        self,
        session_id: str,
        *,
        created_at_gt: Union[str, NotGiven] = NOT_GIVEN,
        created_at_gte: Union[str, NotGiven] = NOT_GIVEN,
        created_at_lt: Union[str, NotGiven] = NOT_GIVEN,
        created_at_lte: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        order: Union[str, NotGiven] = NOT_GIVEN,
        page: Union[str, NotGiven] = NOT_GIVEN,
        types: Union[List[str], NotGiven] = NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> ListSessionEventsResponse:
        """Async variant of list()."""
        if not session_id:
            raise ValueError("session_id is required")
        query = _list_events_query(
            created_at_gt=created_at_gt,
            created_at_gte=created_at_gte,
            created_at_lt=created_at_lt,
            created_at_lte=created_at_lte,
            limit=limit,
            order=order,
            page=page,
            types=types,
        )
        merged_query: Dict[str, Any] = {**query, **(extra_query or {})}
        return await self._get(
            f"/sessions/{session_id}/events",
            options=make_request_options(
                extra_headers=extra_headers, extra_query=merged_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=ListSessionEventsResponse,
        )

    async def stream(
        self,
        session_id: str,
        *,
        event_deltas: Union[List[str], None] = None,
        auto_reconnect: bool = True,
        on_reconnect: Optional[Callable[[str], Union[None, Awaitable[None]]]] = None,
        timeout: Union[float, None] = None,
    ) -> AsyncIterator[SessionStreamEvent]:
        """Async variant of :meth:`SessionEvents.stream`. Yields
        :class:`SessionStreamEvent` for each SSE frame.

        Reconnect by default after drain, EOF or transport failure.
        After each successful reconnect, the SDK calls ``on_reconnect``
        with the last event ID (an empty string if none was seen). If the
        callback returns an awaitable, the SDK awaits it before yielding
        events from the new connection.
        The SDK does not replay missed events. Set ``auto_reconnect=False``
        if your application handles reconnection or expects iteration to
        stop at EOF. A ``[DONE]`` frame or ``session.deleted`` event always
        ends the stream, even when reconnection is enabled.
        """
        if not session_id:
            raise ValueError("session_id is required")
        client = self._client._client  # httpx.AsyncClient
        base = str(self._client._base_url).rstrip("/")
        url = f"{base}/sessions/{session_id}/events/stream"
        stream_kwargs: Dict[str, Any] = {"timeout": timeout}
        if event_deltas:
            stream_kwargs["params"] = [("event_deltas", name) for name in event_deltas]
        attempt = 0
        last_id = ""
        retry_after = None
        while True:
            if attempt:
                await anyio.sleep(retry_after or _backoff(attempt - 1))
                retry_after = None
            headers = {**self._client.default_headers(), "Accept": "text/event-stream"}
            async with AsyncExitStack() as stack:
                try:
                    resp = await stack.enter_async_context(client.stream("GET", url, headers=headers, **stream_kwargs))
                    resp.stream = _SessionByteStream(cast(httpx.AsyncByteStream, resp.stream))
                    await _araise_for_stream_status(self, resp)
                    _check_sse(resp)
                except (httpx.TransportError, ArkAPIStatusError) as exc:
                    retry_after = _retry_after(self, attempt, exc)
                    attempt += 1
                    continue
                if attempt and on_reconnect is not None:
                    result = on_reconnect(last_id)
                    if inspect.isawaitable(result):
                        await result
                frames = _SessionFrames()
                try:
                    async for line in resp.aiter_lines():
                        if line == ": heartbeat":
                            attempt = 0
                        if auto_reconnect and line.strip() == ": server draining, reconnect":
                            break
                        event = frames.feed(line)
                        if event is not None:
                            attempt = 0
                            last_id = getattr(event.data, "id", "") or last_id
                            yield event
                        if frames.done:
                            return
                except httpx.TransportError:
                    if not auto_reconnect or attempt >= _MAX_RECONNECTS:
                        raise
            if not auto_reconnect:
                return
            attempt += 1
