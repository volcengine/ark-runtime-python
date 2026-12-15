# Ark Runtime Python SDK

The official Python library for accessing ModelArk on Volcengine and BytePlus. It provides synchronous and asynchronous clients, typed models, streaming, authentication, retries, and timeout configuration.

## Installation

```bash
pip install arkruntime
```

## Choose Volcengine or BytePlus

Set `ARK_API_KEY`, then choose the client factory for the service you use. The factory configures the correct base URL and region; request construction and all subsequent SDK calls are the same.

### Volcengine (China)

```python
from arkruntime import Ark

client = Ark.volc()
# or explicitly: Ark.volc(api_key="your-api-key")
```

### BytePlus (BP)

```python
from arkruntime import Ark

client = Ark.byteplus()
# or explicitly: Ark.byteplus(api_key="your-api-key")
```

Use a model ID available in the corresponding Volcengine or BytePlus account. Model IDs can differ between the two services; the examples use `doubao-seed-2-1-pro-260628` for Volcengine and `seed-2-0-lite-260428` for BytePlus. Override either default with `ARK_MODEL`.

The async client provides the same factories: `AsyncArk.volc()` and `AsyncArk.byteplus()`.

## Quick start

### Responses API

```python
import os
from arkruntime import Ark

client = Ark.volc()

response = client.responses.create(
    model=os.environ.get("ARK_MODEL", "doubao-seed-2-1-pro-260628"),
    input="Explain how large language models work in three sentences.",
)
for item in response.output or []:
    if item.type == "message":
        for content in item.content:
            if content.type == "output_text":
                print(content.text)
```

For BytePlus, change only the client line to `client = Ark.byteplus()` and set `ARK_MODEL` to a BytePlus model ID.

## Usage

### Chat Completions

```python
import os
from arkruntime import Ark

client = Ark.volc()

completion = client.chat.completions.create(
    model=os.environ.get("ARK_MODEL", "doubao-seed-2-1-pro-260628"),
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Write a haiku about programming."},
    ],
)
print(completion.choices[0].message.content)
```

## Streaming

Both the Responses and Chat Completions APIs support streaming via `stream=True`.

### Streaming responses

```python
import os
from arkruntime import Ark

client = Ark.volc()

stream = client.responses.create(
    model=os.environ.get("ARK_MODEL", "doubao-seed-2-1-pro-260628"),
    input="Count from 1 to 10 slowly.",
    stream=True,
)
for event in stream:
    print(event)
```

### Streaming chat completions

```python
import os
from arkruntime import Ark

client = Ark.volc()

stream = client.chat.completions.create(
    model=os.environ.get("ARK_MODEL", "doubao-seed-2-1-pro-260628"),
    messages=[{"role": "user", "content": "Count from 1 to 10 slowly."}],
    stream=True,
)
for chunk in stream:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="", flush=True)
```

## Async usage

Every synchronous method has an async counterpart on `AsyncArk`.

```python
import asyncio
import os
from arkruntime import AsyncArk

client = AsyncArk.volc()


async def main():
    response = await client.responses.create(
        model=os.environ.get("ARK_MODEL", "doubao-seed-2-1-pro-260628"),
        input="Explain quantum computing briefly.",
    )
    for item in response.output or []:
        if item.type == "message":
            for content in item.content:
                if content.type == "output_text":
                    print(content.text)


asyncio.run(main())
```

## Vision

Pass images alongside text using multimodal content blocks.

```python
import os
from arkruntime import Ark

client = Ark.volc()

completion = client.chat.completions.create(
    model=os.environ.get("ARK_MODEL", "doubao-seed-2-1-pro-260628"),
    messages=[
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "What is in this image?"},
                {"type": "image_url", "image_url": {"url": "https://example.com/photo.jpg"}},
            ],
        }
    ],
)
print(completion.choices[0].message.content)
```

## Function calling

```python
import json
import os
from arkruntime import Ark

client = Ark.volc()

tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get the current weather for a location.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "City name"},
                },
                "required": ["location"],
            },
        },
    }
]

completion = client.chat.completions.create(
    model=os.environ.get("ARK_MODEL", "doubao-seed-2-1-pro-260628"),
    messages=[{"role": "user", "content": "What is the weather in Beijing?"}],
    tools=tools,
)

tool_call = completion.choices[0].message.tool_calls[0]
print(f"Function: {tool_call.function.name}")
print(f"Arguments: {tool_call.function.arguments}")
```

## File uploads

```python
from arkruntime import Ark

client = Ark.volc()

# Upload a file
file = client.files.create(file=open("data.jsonl", "rb"), purpose="batch")
print(file.id)

# List files
for f in client.files.list():
    print(f.id, f.filename)

# Delete a file
client.files.delete(file.id)
```

## Error handling

The SDK raises typed exceptions for API errors.

```python
from arkruntime import Ark
from arkruntime._exceptions import ArkAPIError, ArkRateLimitError, ArkAuthenticationError

client = Ark.volc()

try:
    client.chat.completions.create(
        model="doubao-seed-2-1-pro-260628",
        messages=[{"role": "user", "content": "Hello"}],
    )
except ArkRateLimitError:
    print("Rate limited — back off and retry.")
except ArkAuthenticationError:
    print("Invalid API key.")
except ArkAPIError as e:
    print(f"API error {e.status_code}: {e}")
```

The exception hierarchy:

```
ArkError
 +-- ArkAPIError
      +-- ArkAPIStatusError
      |    +-- ArkBadRequestError          (400)
      |    +-- ArkAuthenticationError       (401)
      |    +-- ArkPermissionDeniedError     (403)
      |    +-- ArkNotFoundError             (404)
      |    +-- ArkConflictError             (409)
      |    +-- ArkUnprocessableEntityError  (422)
      |    +-- ArkRateLimitError            (429)
      |    +-- ArkInternalServerError       (500)
      +-- ArkAPIConnectionError
      |    +-- ArkAPITimeoutError
      +-- ArkAPIResponseValidationError
```

## Retries and timeouts

The client automatically retries failed requests (default: 2 retries) with backoff for transient errors.

```python
from arkruntime import Ark

# Customize retries and timeout
client = Ark.volc(
    max_retries=5,
    timeout=120.0,  # seconds
)
```

Per-request overrides are also supported:

```python
client.chat.completions.create(
    model="doubao-seed-2-1-pro-260628",
    messages=[{"role": "user", "content": "Hello"}],
    timeout=30.0,
)
```

## Audio generation

`client.audio_generation.create(...)` supports reference audio generation, audio
separation, and video dubbing through `POST /api/v3/contents/generations`. It returns
an `AudioGenerationResponse` with typed audio tracks, subtitle artifacts, and usage.
This is a complete JSON response, not a task to poll or an SSE stream.

Use a model or endpoint enabled for this API. For example, with `ARK_API_KEY`,
`ARK_AUDIO_MODEL`, and `AUDIO_URL` set in your environment:

```python
import os
from arkruntime import Ark
from arkruntime.types.audio_generation import AudioRole

with Ark.volc(timeout=600.0) as client:
    result = client.audio_generation.create(
        model=os.environ["ARK_AUDIO_MODEL"],
        content=[
            {"type": "text", "text": "Read this sentence aloud."},
            {
                "type": "audio_url",
                "audio_url": {"url": os.environ["AUDIO_URL"]},
                "role": AudioRole.reference_audio,
            },
        ],
    )
    print(result.content)
```

For asynchronous Python calls, use `AsyncArk` and
`await client.audio_generation.create(...)`; the endpoint still returns the same
complete JSON response. Optional arguments are omitted by default; passing `None`
sends JSON `null`. Explicit `False`, `0`, and empty lists are preserved. The server
validates scene-specific combinations; in particular, omit reference-only audio
rate controls for separation and dubbing.

The [audio generation example](./examples/volc/audio_generation.py) includes all
three scenes and a `--async` option. It sends one real, potentially billable request
only when run explicitly. Standard `extra_headers`, `extra_query`, `extra_body`,
and per-request `timeout` options are supported.

## Batch inference

`client.batch.*` provides a synchronous high-throughput path with per-model concurrency control and automatic retry on `408`/`409`/`429`/`5xx`. See the [batch examples](./examples/batch) for thread-pool and async fan-out patterns.

```python
from arkruntime import Ark

client = Ark.volc(timeout=24 * 3600)

result = client.batch.chat.completions.create(
    model="doubao-seed-2-1-pro-260628",
    messages=[{"role": "user", "content": "Hello"}],
)
print(result)
```

## Examples

For detailed usage guidance and legacy migration, see
[`docs/README.md`](docs/README.md) and
[`docs/migration.md`](docs/migration.md).

See the [examples/](./examples) directory for runnable scripts:

- `volc/` -- Volcengine China examples for Chat, Responses, images, video generation, embeddings, files, tokenization, batch APIs, and resource APIs
- `byteplus/` -- supported BytePlus counterparts using the BytePlus client and regional model IDs

MCP examples are provided for both clouds and explicitly send `ark-beta-mcp: true`. Other built-in-tool examples are CN-only and show their required beta headers.

## Managed Agents multiagent updates

`MultiagentType` is a string enum. Its wire value remains `coordinator` or
`multiagent_20261001`, while `str(config.type)` includes the enum class name.
Use `.value` when an application needs the wire string.

`MultiagentConfig` represents Create and Response values, while
`MultiagentPatch` represents Update fields: `coordinator` uses `agents` and
`multiagent_20261001` uses `subagents`. The patch model separately represents
omitted and explicit-null values.

When updating an Agent, omit `multiagent` to leave the topology unchanged, pass
`multiagent=None` to remove it, or pass `agents=[]` to clear a coordinator's
agent roster.

## Managed Agents session event reconnection

Session event streams automatically reconnect after a server drain, unexpected EOF or transport failure. The initial open still reports errors directly. After a disconnect the SDK tries up to three times with randomized exponential backoff. A data frame or heartbeat resets the retry count. A `session.deleted` event or `[DONE]` ends the stream.

The optional callback runs after each successful reopen, before the next event. It receives the last nonempty event ID, or an empty string if none was observed. The SDK does not replay missed events. Use the callback to reconcile history and deduplicate events when your application needs it.

Pass `auto_reconnect=False` to keep a single connection. Async clients also accept an async callback and await it before delivering events.

```python
from contextlib import closing

with closing(
    client.sessions.events.stream(
        session_id,
        auto_reconnect=True,
        on_reconnect=lambda last_id: print("Reconnected after", last_id),
    )
) as events:
    for event in events:
        print(event.type)
```

## Self-hosted MCP tools

The self-hosted worker core exposes a protocol-independent `MCPClient`
interface without requiring the official MCP package. Install the optional
adapter on Python 3.10 or newer when using an official MCP `ClientSession`:

```bash
pip install 'arkruntime[mcp]'
```

The official adapter runs through an AnyIO `BlockingPortal`, so it works with
both asyncio and Trio backends. Create the portal and MCP `ClientSession` in
the same AnyIO lifecycle, then use `custom_tool_items()` for the Agent
declaration and `mcp_tools()` for the worker registry. Keep both alive for the
entire worker lifetime. See the runnable
[`self_hosted_mcp_worker`](./examples/self_hosted_mcp_worker) example.

`EnvironmentWorkerOptions` exposes `prefer_stream` and
`stream_timeout_seconds`; the defaults remain stream mode. The timeout is applied
to httpx connect/read phases, so a stream that receives no bytes for 30 seconds
reconnects rather than expiring after 30 seconds in total. Worker logs record
stream connection attempts, the first business event, session status
transitions, reconnects, and a warning when a running session has made no
business progress for 60 seconds. Periodic `span.*` events do not count as
business progress. These logs do not add an automatic progress timeout.

The adapter wraps an already connected MCP `ClientSession`, so applications may
use stdio or another transport supported by their MCP client. One client
session is reused across all Managed Agents Sessions handled by the worker;
calls do not automatically include a Managed Agents `session_id` or `work_id`,
and Session idle/deletion is not an MCP lifecycle notification. Use stateless
tools or implement explicit tenant/session isolation in the MCP server.

Applications that cannot install the optional package may implement
`arkruntime.selfhosted.MCPClient` directly. The core SDK continues to support
Python 3.8, while the official MCP adapter requires Python 3.10 or newer.

Managed Agents currently accepts the top-level JSON Schema fields `type`,
`properties`, and `required`. The helper keeps those fields structured, inlines
local `$defs` and `definitions` references used by properties, and appends other
top-level constraints as compact JSON to the tool description. The MCP server
remains the authoritative validator when the worker executes the call. Agent
tool descriptions, including appended constraints, must fit within 10,000
characters.

Fetch every `tools/list` page, then use the exact same selected definitions for
the Agent and worker. Managed Agents currently accepts at most eight custom
tools per Agent. Tool discovery happens at worker startup, so update the Agent
while it is idle and restart the worker whenever the MCP server changes its
tool list.

Custom tools do not use Managed Agents permission policies. The worker executes
each matching call, so implement approval, authorization, and operation
allowlists in the MCP server or a wrapper tool. Only wrap trusted servers,
avoid names that collide with built-in Agent tools, add prefixes when multiple
servers expose the same name, and configure an MCP client timeout. Client-side
MCP servers run with the worker's OS, filesystem, and network permissions, not
in a Managed Agents sandbox. Run them with least privilege and a minimal
environment, and do not pass `ARK_API_KEY` to an MCP subprocess. Tool names,
descriptions, inputs, and results enter the model context and must be treated
as untrusted content.

### Tool result support

The worker preserves MCP `isError` and supports text, `image/jpeg`,
`image/png`, `image/gif`, and `image/webp` image blocks. Embedded resources may
contain the same image MIME types, `application/pdf`, or text whose MIME type is
absent, empty, or starts with `text/`. When a result has no content blocks but
has `structuredContent`, the helper serializes it as compact JSON text.

Audio, resource links, unknown content types, and other resource MIME types
become an error result. If a result mixes supported and unsupported blocks, the
whole converted result is an error; the supported blocks are not returned
separately.

## Requirements

- Python >= 3.8
- httpx >= 0.23.0
- pydantic >= 2.0
- typing-extensions >= 4.7

## License

This project is licensed under the Apache License 2.0. See [LICENSE](./LICENSE).
For third-party open-source software notices, see
[THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).
