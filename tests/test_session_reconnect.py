import httpx
import pytest

from arkruntime import Ark, AsyncArk
from arkruntime._exceptions import ArkAuthenticationError

SSE = {"Content-Type": "text/event-stream; charset=utf-8"}
FIRST = 'data: {"id":"e1","type":"future.event"}\n\n'
LAST = 'data: {"type":"session.deleted"}\n\n'


@pytest.fixture(autouse=True)
def mock_credentials(monkeypatch):
    monkeypatch.setenv("ARK_API_KEY", "placeholder")


@pytest.mark.parametrize("end", [": server draining, reconnect\n\n" + LAST, "", "data: truncated"])
def test_reconnect_before_delivery(end):
    seen = []
    urls = []

    def handle(request):
        urls.append(request.url)
        if len(urls) == 2:
            return httpx.Response(503, text="busy")
        return httpx.Response(200, headers=SSE, text=FIRST + end if len(urls) == 1 else LAST)

    with Ark(http_client=httpx.Client(transport=httpx.MockTransport(handle))) as client:
        for event in client.sessions.events.stream("s", event_deltas=["agent.message"], on_reconnect=seen.append):
            seen.append(event.type)
    assert seen == ["future.event", "e1", "session.deleted"]
    assert len(urls) == 3 and len(set(urls)) == 1


def test_disable_close_auth_and_limit(monkeypatch):
    monkeypatch.setattr("arkruntime.resources.sessions.session_events.random.uniform", lambda *args: 0)

    calls = []

    def handle(request):
        calls.append(request)
        if len(calls) == 4:
            return httpx.Response(401, text="unauthorized")
        return httpx.Response(200, headers=SSE, text=FIRST if len(calls) <= 2 else "")

    with Ark(http_client=httpx.Client(transport=httpx.MockTransport(handle))) as client:
        stream = client.sessions.events.stream
        assert len(list(stream("s", auto_reconnect=False))) == 1
        it = stream("s")
        next(it)
        it.close()
        assert len(calls) == 2
        with pytest.raises(ArkAuthenticationError):
            list(stream("s"))
        with pytest.raises(ConnectionError):
            list(stream("s"))
        assert len(calls) == 8


@pytest.mark.asyncio
async def test_async_reconnect_and_disable():
    responses = iter([True, True, False])
    seen = []

    async def callback(last_id):
        seen.append(last_id)

    def handle(request):
        return httpx.Response(
            200, headers=SSE, text=FIRST + ": server draining, reconnect\n\n" if next(responses) else "data: [DONE]\n\n"
        )

    async with AsyncArk(http_client=httpx.AsyncClient(transport=httpx.MockTransport(handle))) as client:
        stream = client.sessions.events.stream
        assert len([e async for e in stream("s", auto_reconnect=False)]) == 1
        assert len([e async for e in stream("s", on_reconnect=callback)]) == 1
    assert seen == ["e1"]


def test_network_failure_then_callback_error_is_not_retried():
    class BrokenStream(httpx.SyncByteStream):
        def __iter__(self):
            yield FIRST.encode()
            raise httpx.ReadError("connection reset")

    requests = []

    def handle(request):
        requests.append(request)
        if len(requests) == 1:
            return httpx.Response(200, headers=SSE, stream=BrokenStream())
        return httpx.Response(200, headers=SSE, text=LAST)

    def callback(event_id):
        assert event_id == "e1"
        raise httpx.ReadError("application error")

    with Ark(http_client=httpx.Client(transport=httpx.MockTransport(handle))) as client:
        with pytest.raises(httpx.ReadError, match="application error"):
            list(client.sessions.events.stream("s", on_reconnect=callback))
    assert len(requests) == 2


class BrokenBody(httpx.SyncByteStream, httpx.AsyncByteStream):
    def __iter__(self):
        raise httpx.ReadError("interrupted error response")

    async def __aiter__(self):
        for chunk in self:
            yield chunk


def test_reopen_checks_status_and_media_type(monkeypatch):
    sleeps = []
    seen = []
    monkeypatch.setattr("arkruntime.resources.sessions.session_events.time.sleep", sleeps.append)
    responses = iter(
        [
            httpx.Response(200, headers=SSE, text=FIRST),
            httpx.Response(429, headers={"Retry-After": "10"}),
            httpx.Response(200, text="not an event stream"),
            httpx.Response(200, headers=SSE, text=LAST),
            httpx.Response(200, headers=SSE, text=FIRST),
            httpx.Response(401, stream=BrokenBody()),
        ]
    )
    with Ark(http_client=httpx.Client(transport=httpx.MockTransport(lambda req: next(responses)))) as client:
        stream = client.sessions.events.stream
        assert len(list(stream("s", on_reconnect=seen.append))) == 2
        assert sleeps[1] == 10
        assert seen == ["e1"]
        with pytest.raises(ArkAuthenticationError) as error:
            list(stream("s"))
        assert isinstance(error.value.__cause__, httpx.ReadError)


@pytest.mark.asyncio
async def test_async_reopen_checks_status_and_media_type(monkeypatch):
    sleeps = []
    seen = []

    async def sleep(delay):
        sleeps.append(delay)

    monkeypatch.setattr("arkruntime.resources.sessions.session_events.anyio.sleep", sleep)
    responses = iter(
        [
            httpx.Response(200, headers=SSE, text=FIRST),
            httpx.Response(429, headers={"retry-after-ms": "5000"}),
            httpx.Response(200, text="not an event stream"),
            httpx.Response(200, headers=SSE, text=LAST),
            httpx.Response(200, headers=SSE, text=FIRST),
            httpx.Response(401, stream=BrokenBody()),
        ]
    )
    async with AsyncArk(
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(lambda req: next(responses)))
    ) as client:
        stream = client.sessions.events.stream
        assert len([e async for e in stream("s", on_reconnect=seen.append)]) == 2
        assert sleeps[1] == 5
        assert seen == ["e1"]
        with pytest.raises(ArkAuthenticationError) as error:
            _ = [e async for e in stream("s")]
        assert isinstance(error.value.__cause__, httpx.ReadError)


@pytest.mark.asyncio
async def test_async_callback_cancellation_closes_response():
    import anyio

    closed = []

    class Stream(httpx.AsyncByteStream):
        async def aclose(self):
            await anyio.sleep(0)
            closed.append(True)

    responses = iter([httpx.Response(200, headers=SSE, text=FIRST), httpx.Response(200, headers=SSE, stream=Stream())])
    async with AsyncArk(
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(lambda req: next(responses)))
    ) as client:
        with anyio.CancelScope() as scope:

            async def cancel(last_id):
                scope.cancel()
                await anyio.sleep(0)

            _ = [e async for e in client.sessions.events.stream("s", on_reconnect=cancel)]
        assert closed == [True]


@pytest.mark.asyncio
async def test_async_cancel_during_automatic_eof_close():
    import anyio

    closed = []

    class Stream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield b": ready\n\n"

        async def aclose(self):
            scope.cancel()
            await anyio.sleep(0)
            closed.append(True)

    responses = iter([httpx.Response(200, headers=SSE, text=FIRST), httpx.Response(200, headers=SSE, stream=Stream())])
    transport = httpx.MockTransport(lambda req: next(responses))
    async with AsyncArk(http_client=httpx.AsyncClient(transport=transport)) as client:
        with anyio.CancelScope() as scope:
            _ = [e async for e in client.sessions.events.stream("s")]
    assert closed == [True]


@pytest.mark.asyncio
@pytest.mark.parametrize("cancellations", [1, 2])
async def test_task_cancel_at_reconnected_eof_releases_pool_slot(cancellations):
    import asyncio

    async def serve(reader, writer):
        try:
            await reader.readuntil(b"\r\n\r\n")
            writer.write(
                b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nConnection: close\r\n\r\n" + FIRST.encode()
            )
            await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()

    requests = []

    released = asyncio.Event()

    async def trace(name, info):
        if name == "http11.response_closed.started":
            for _ in range(cancellations):
                task.cancel()
                await asyncio.sleep(0)
            await asyncio.sleep(0.05)
        elif name == "http11.response_closed.complete":
            released.set()

    async def on_request(request):
        requests.append(request)
        if len(requests) == 2:
            request.extensions["trace"] = trace

    async def consume():
        return [event async for event in client.sessions.events.stream("s")]

    async with await asyncio.start_server(serve, "127.0.0.1", 0) as server:
        url = f"http://127.0.0.1:{server.sockets[0].getsockname()[1]}"
        http = httpx.AsyncClient(
            limits=httpx.Limits(max_connections=1), event_hooks={"request": [on_request]}, trust_env=False
        )
        async with AsyncArk(http_client=http, base_url=url) as client:
            task = asyncio.create_task(consume())
            with pytest.raises(asyncio.CancelledError):
                await asyncio.wait_for(task, timeout=3)
            assert released.is_set()
            assert len(requests) == 2
            assert (await http.get(url, timeout=1)).status_code == 200
