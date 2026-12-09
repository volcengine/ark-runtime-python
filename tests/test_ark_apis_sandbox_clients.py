# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0

import asyncio
import json
import secrets

import httpx
import pytest

from arkruntime import Ark, AsyncArk
from arkruntime._exceptions import ArkBadRequestError
from arkruntime.types import base_template, environment, sandbox_instance, sandbox_metric, sandbox_snapshot, session
from arkruntime.types.sandbox_snapshot.Ark.SandboxInstance import FrozenMountSpec as SnapshotFrozenMountSpec
from arkruntime.types.session import ForkSessionRequest

# Exercise real SDK entry points and inspect the encoded HTTP request independently.
INSTANCE = "/sandbox_instances"
SNAPSHOT = "/sandbox_snapshots"
TEMPLATE = "/base_templates"
BUILD = "/environments/env%2F1/builds"
KEY = {"idempotency_key": "retry-1"}

CASES = [
    ("sessions.archive", "POST", "/sessions/s%2F1/archive", {"session_id": "s/1"}, "Session"),
    (
        "sessions.archive",
        "POST",
        "/sessions/s%2F1/archive",
        {"session_id": "s/1", "request": {"sandbox": {"sandbox_id": "sbi-client"}}},
        "Session",
    ),
    ("environments.list", "GET", "/environments", {}, "ListEnvironmentsResponse"),
    ("environments.list", "GET", "/environments?tag=template", {"tag": "template"}, "ListEnvironmentsResponse"),
    ("environments.list", "GET", "/environments?tag=environment", {"tag": "environment"}, "ListEnvironmentsResponse"),
    (
        "sandbox_instances.create",
        "POST",
        INSTANCE,
        {**KEY, "request": {"name": "box", "environment_id": "env"}},
        "SandboxInstance",
    ),
    (
        "sandbox_instances.list",
        "GET",
        INSTANCE + "?instance_name=work&limit=2",
        {"instance_name": "work", "limit": 2},
        "ListSandboxInstancesResponse",
    ),
    ("sandbox_instances.retrieve", "GET", INSTANCE + "/a%2Fb", {"id": "a/b"}, "SandboxInstance"),
    (
        "sandbox_instances.update",
        "POST",
        INSTANCE + "/i",
        {"id": "i", "request": {"ttl_seconds": 60}},
        "SandboxInstance",
    ),
    ("sandbox_instances.delete", "DELETE", INSTANCE + "/i?force=false", {"id": "i", "force": False}, "SandboxInstance"),
    (
        "sandbox_instances.list_events",
        "GET",
        INSTANCE + "/i/events?page=next",
        {"id": "i", "page": "next"},
        "ListSandboxInstanceEventsResponse",
    ),
    (
        "sandbox_instances.pause",
        "POST",
        INSTANCE + "/i/pause",
        {"id": "i", **KEY, "request": {"force": False}},
        "SandboxInstance",
    ),
    ("sandbox_instances.resume", "POST", INSTANCE + "/i/resume", {"id": "i", **KEY, "request": {}}, "SandboxInstance"),
    ("sandbox_instances.terminal", "POST", INSTANCE + "/i/terminal", {"id": "i"}, "SandboxTerminal"),
    (
        "sandbox_metrics.list",
        "GET",
        INSTANCE + "/metrics?ids=a&ids=b",
        {"ids": ["a", "b"]},
        "ListSandboxMetricsResponse",
    ),
    (
        "sandbox_metrics.retrieve",
        "GET",
        INSTANCE + "/i/metrics?start=0&end=1",
        {"id": "i", "start": 0, "end": 1},
        "GetSandboxMetricsResponse",
    ),
    (
        "sandbox_snapshots.create",
        "POST",
        SNAPSHOT,
        {**KEY, "request": {"name": "snapshot", "environment_id": "env"}},
        "SandboxSnapshot",
    ),
    (
        "sandbox_snapshots.list",
        "GET",
        SNAPSHOT + "?environment_id=env",
        {"environment_id": "env"},
        "ListSandboxSnapshotsResponse",
    ),
    ("sandbox_snapshots.retrieve", "GET", SNAPSHOT + "/s", {"id": "s"}, "SandboxSnapshot"),
    ("sandbox_snapshots.delete", "DELETE", SNAPSHOT + "/s", {"id": "s"}, "SandboxSnapshot"),
    (
        "sandbox_snapshots.restore",
        "POST",
        SNAPSHOT + "/s/restore",
        {"id": "s", **KEY, "request": {"name": "restored"}},
        "SandboxInstance",
    ),
    ("base_templates.list", "GET", TEMPLATE, {}, "BaseTemplatesListResponse"),
    ("base_templates.retrieve", "GET", TEMPLATE + "/base", {"template_id": "base"}, "BaseTemplateVersion"),
    (
        "base_templates.list_versions",
        "GET",
        TEMPLATE + "/base/versions?limit=1",
        {"template_id": "base", "limit": 1},
        "BaseTemplatesListResponse",
    ),
    (
        "base_templates.retrieve_version",
        "GET",
        TEMPLATE + "/base/versions/v1",
        {"template_id": "base", "version": "v1"},
        "BaseTemplateVersion",
    ),
    ("environments.builds.create", "POST", BUILD, {"environment_id": "env/1", **KEY}, "EnvironmentBuild"),
    (
        "environments.builds.list",
        "GET",
        BUILD + "?before=4",
        {"environment_id": "env/1", "before": "4"},
        "ListEnvironmentBuildsResponse",
    ),
    (
        "sessions.fork",
        "POST",
        "/sessions/s/fork",
        {"session_id": "s", "request": {"title": "copy"}},
        "Session",
    ),
    (
        "sessions.resources.list",
        "GET",
        "/sessions/s%2F1/resources",
        {"session_id": "s/1"},
        "ListSessionResourcesResponse",
    ),
    (
        "sessions.resources.list",
        "GET",
        "/sessions/s%2F1/resources?limit=2&after=a%2Bb",
        {"session_id": "s/1", "limit": 2, "after": "a+b"},
        "ListSessionResourcesResponse",
    ),
    (
        "sessions.resources.retrieve",
        "GET",
        "/sessions/s%2F1/resources/r%2F1",
        {"session_id": "s/1", "resource_id": "r/1"},
        "SessionResource",
    ),
]


@pytest.mark.parametrize("name,verb,url,kwargs,response_type", CASES, ids=[case[0] for case in CASES])
@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_transport(name, verb, url, kwargs, response_type, asynchronous):
    def respond(request):
        assert request.method == verb
        assert request.url.raw_path.decode() == "/api/v3" + url
        assert request.headers.get("Idempotency-Key") == kwargs.get("idempotency_key")
        if "request" in kwargs:
            assert json.loads(request.content) == kwargs["request"]
        else:
            assert request.content == b""
        return httpx.Response(202 if verb == "POST" and "idempotency_key" in kwargs else 200, json={})

    def invoke(client):
        resource = client
        for part in name.split("."):
            resource = getattr(resource, part)
        if name == "sessions.archive" and "request" in kwargs:
            return resource(kwargs["session_id"], request=session.ArchiveSessionRequest(**kwargs["request"]))
        if name == "sessions.fork":
            return resource(kwargs["session_id"], ForkSessionRequest(**kwargs["request"]))
        return resource(**kwargs)

    result = send(asynchronous, respond, invoke)
    modules = {
        "sandbox_instances": sandbox_instance,
        "sandbox_snapshots": sandbox_snapshot,
        "sandbox_metrics": sandbox_metric,
        "sessions": session,
        "base_templates": base_template,
        "environments": environment,
    }
    assert isinstance(result, getattr(modules[name.split(".")[0]], response_type))


def send(asynchronous, respond, invoke):
    options = {"api_key": secrets.token_hex(16), "base_url": "https://example.test/api/v3", "max_retries": 0}
    transport = httpx.MockTransport(respond)
    if asynchronous:

        async def run():
            async with AsyncArk(http_client=httpx.AsyncClient(transport=transport), **options) as client:
                return await invoke(client)

        return asyncio.run(run())
    with Ark(http_client=httpx.Client(transport=transport), **options) as client:
        return invoke(client)


@pytest.mark.parametrize("status", [202, 204, 200, 400])
@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_delete_responses(status, asynchronous):
    def respond(request):
        assert request.method == "DELETE"
        if status == 204:
            return httpx.Response(status)
        if status == 400:
            return httpx.Response(status, json={"error": {"code": "InvalidParameter", "message": "invalid"}})
        return httpx.Response(status, json={"id": "sbi-test"})

    def invoke(client):
        return client.sandbox_instances.delete("sbi-test")

    if status == 400:
        with pytest.raises(ArkBadRequestError) as error:
            send(asynchronous, respond, invoke)
        assert error.value.status_code == 400
    else:
        result = send(asynchronous, respond, invoke)
        if status == 204:
            assert result is None
        else:
            assert result.id == "sbi-test"


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_create_session_with_private_memory(asynchronous):
    binding = {"sandbox_id": "sbi-example"}
    resources = [{"type": "memory_store", "memory_store_id": "mem-example", "access": "read_only"}]

    def respond(request):
        assert request.method == "POST" and request.url.path == "/api/v3/sessions"
        assert json.loads(request.content) == {
            "agent": "agent-example",
            "sandbox": binding,
            "resources": resources,
            "initial_events": [],
        }
        return httpx.Response(200, json={"id": "sesn-example", "sandbox": binding})

    result = send(
        asynchronous,
        respond,
        lambda client: client.sessions.create(
            agent="agent-example",
            sandbox=session.SandboxBinding(**binding),
            resources=resources,
            initial_events=[],
        ),
    )
    assert result.id == "sesn-example"
    assert result.sandbox.sandbox_id == binding["sandbox_id"]


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        ({"vault_ids": []}, {"vault_ids": []}),
        ({"sandbox": session.SandboxBinding(sandbox_id="sbi-target")}, {"sandbox": {"sandbox_id": "sbi-target"}}),
        (
            {"sandbox": {"sandbox_id": "sbi-current"}, "vault_ids": []},
            {"sandbox": {"sandbox_id": "sbi-current"}, "vault_ids": []},
        ),
    ],
    ids=["no-binding", "move", "assert-current"],
)
def test_upgrade_session_sandbox(asynchronous, kwargs, expected):
    def respond(request):
        assert request.method == "POST" and request.url.path == "/api/v3/sessions/sesn-example/upgrades"
        assert json.loads(request.content) == expected
        return httpx.Response(200, json={"id": "sesn-example"})

    result = send(asynchronous, respond, lambda client: client.sessions.upgrade("sesn-example", **kwargs))
    assert result.id == "sesn-example"


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("path", [None, "team-demo/input.csv"])
def test_shared_file_mount_request(asynchronous, path):
    args = {"file_id": "file-example"}
    if path is not None:
        args["mount_path"] = path

    def respond(request):
        assert request.method == "POST" and request.url.path == "/api/v3/sessions/sesn-a/resources"
        assert json.loads(request.content) == {"type": "file", **args}
        return httpx.Response(200, json={"id": "resource-a", "type": "file", **args})

    send(asynchronous, respond, lambda client: client.sessions.resources.create("sesn-a", **args))


@pytest.mark.parametrize("asynchronous", [False, True], ids=["sync", "async"])
def test_legacy_session_create_and_list(asynchronous):
    field = "sandbox_instance_id"
    box = "sbi-compat"
    row = {"id": "sesn-example", field: box}

    def create(request):
        assert request.method == "POST" and request.url.path == "/api/v3/sessions"
        assert json.loads(request.content) == {"agent": "agent-example", field: box}
        return httpx.Response(200, json=row)

    result = send(
        asynchronous, create, lambda client: client.sessions.create(agent="agent-example", sandbox_instance_id=box)
    )
    assert result.sandbox_instance_id == box

    for arg, wire in [(field, field), ("sandbox_id", "sandbox.sandbox_id")]:

        def respond(request):
            assert request.method == "GET" and request.url.path == "/api/v3/sessions"
            assert dict(request.url.params) == {wire: box}
            return httpx.Response(200, json={"data": [row]})

        result = send(asynchronous, respond, lambda client: client.sessions.list(**{arg: box}))
        assert result.data[0].sandbox_instance_id == box


@pytest.mark.parametrize("mounts", [{}, {"mounts": []}])
def test_sandbox_mount_presence(mounts):
    request = sandbox_instance.CreateSandboxInstanceRequest(
        name="box", environment_id="env-example", runtime="codex", config_overrides=mounts
    )

    def respond(wire):
        assert json.loads(wire.content) == {
            "name": "box",
            "environment_id": "env-example",
            "runtime": "codex",
            "config_overrides": mounts,
        }
        return httpx.Response(202, json={"id": "sbi-example"})

    send(False, respond, lambda client: client.sandbox_instances.create(request, **KEY))


@pytest.mark.parametrize(
    "fields",
    [{}, {"mounts": []}, {"mounts": [{"type": "tos", "bucket": "bucket", "prefix": "dir/", "access": "read_only"}]}],
)
def test_original_environment_mount_position(fields):
    config = {"type": "cloud", **fields}
    request = environment.CreateEnvironmentRequest(name="box", config=config)
    assert request.model_dump(mode="json", exclude_unset=True)["config"] == config


@pytest.mark.parametrize("model", [sandbox_instance.FrozenMountSpec, SnapshotFrozenMountSpec])
def test_original_frozen_mount_without_path_or_access(model):
    fields = {"type": "tos", "bucket": "bucket", "prefix": "dir/"}
    mount = model(**fields)
    assert mount.model_dump(mode="json", exclude_unset=True) == fields
