from __future__ import annotations

from typing import List, Optional
from urllib.parse import quote

from ..._base_client import make_request_options
from ..._compat import cached_property
from ..._managed_agents_serialize import dump_body
from ..._types import NOT_GIVEN, NotGiven
from ...types.session import SandboxBinding, SessionInitialEvents
from ...types.session.agent_identifier import AgentIdentifier
from ...types.session.agent_with_upgrades import AgentWithUpgrades
from ...types.session.archive_session_request import ArchiveSessionRequest
from ...types.session.checkpoint_restore_config import CheckpointRestoreConfig
from ...types.session.delete_session_response import DeleteSessionResponse
from ...types.session.environment_with_upgrades import EnvironmentWithUpgrades
from ...types.session.list_sessions_order import ListSessionsOrder
from ...types.session.list_sessions_response import ListSessionsResponse
from ...types.session.managed_agents_event_params import ManagedAgentsEventParams
from ...types.session.session import Session
from ...types.session.session_resource import SessionResource
from ...types.session.session_status import SessionStatus
from ...types.session.tag import Tag
from ..session_fork import AsyncSessionFork, SessionFork
from .session_events import AsyncSessionEvents, SessionEvents
from .session_resources import AsyncSessionResources, SessionResources
from .session_threads import AsyncSessionThreads, SessionThreads

__all__ = ["Sessions", "AsyncSessions"]

_PREFIX = "/sessions"


def _list_query(
    *,
    sandbox_id: str | NotGiven = NOT_GIVEN,
    sandbox_instance_id: str | NotGiven = NOT_GIVEN,
    include_archived: bool | NotGiven = NOT_GIVEN,
    agent_id=NOT_GIVEN,
    agent_version=NOT_GIVEN,
    created_at_gt=NOT_GIVEN,
    created_at_gte=NOT_GIVEN,
    created_at_lt=NOT_GIVEN,
    created_at_lte=NOT_GIVEN,
    limit=NOT_GIVEN,
    memory_store_id=NOT_GIVEN,
    order=NOT_GIVEN,
    page=NOT_GIVEN,
    status=NOT_GIVEN,
) -> dict:
    q: dict = {}
    for k, v in {
        "agent_id": agent_id,
        "agent_version": agent_version,
        "created_at_gt": created_at_gt,
        "created_at_gte": created_at_gte,
        "created_at_lt": created_at_lt,
        "created_at_lte": created_at_lte,
        "limit": limit,
        "memory_store_id": memory_store_id,
        "order": order,
        "page": page,
        "status": status,
    }.items():
        if v is not NOT_GIVEN and v is not None:
            q[k] = v
    if include_archived is not NOT_GIVEN and include_archived is not None:
        q["include_archived"] = include_archived
    if sandbox_id is not NOT_GIVEN and sandbox_id is not None:
        q["sandbox.sandbox_id"] = sandbox_id
    if sandbox_instance_id is not NOT_GIVEN and sandbox_instance_id is not None:
        q["sandbox_instance_id"] = sandbox_instance_id
    return q


class Sessions(SessionFork):
    @cached_property
    def resources(self) -> SessionResources:
        return SessionResources(self._client)

    @cached_property
    def events(self) -> SessionEvents:
        return SessionEvents(self._client)

    @cached_property
    def threads(self) -> SessionThreads:
        return SessionThreads(self._client)

    def create(
        self,
        *,
        agent: Optional[AgentIdentifier] | NotGiven = NOT_GIVEN,
        environment_id: Optional[str] | NotGiven = NOT_GIVEN,
        tags: Optional[List[Tag]] | NotGiven = NOT_GIVEN,
        resources: Optional[List[SessionResource]] | NotGiven = NOT_GIVEN,
        title: Optional[str] | NotGiven = NOT_GIVEN,
        vault_ids: Optional[List[str]] | NotGiven = NOT_GIVEN,
        checkpoint_id: Optional[str] | NotGiven = NOT_GIVEN,
        checkpoint_restore_config: Optional[CheckpointRestoreConfig] | NotGiven = NOT_GIVEN,
        sandbox: SandboxBinding | dict | NotGiven = NOT_GIVEN,
        sandbox_instance_id: str | NotGiven = NOT_GIVEN,
        initial_events: SessionInitialEvents | NotGiven = NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> Session:
        """Create a Session, or restore one from a checkpoint.

        When ``checkpoint_id`` is given, ``agent`` / ``environment_id`` may
        be omitted and are inherited from the checkpoint snapshot.
        ``resources`` must be omitted when restoring; ``vault_ids`` must be
        omitted for same-account restore.
        """
        return self._post(
            _PREFIX,
            body=dump_body(
                {
                    "agent": agent,
                    "environment_id": environment_id,
                    "tags": tags,
                    "resources": resources,
                    "initial_events": initial_events,
                    "sandbox_instance_id": sandbox_instance_id,
                    "sandbox": sandbox,
                    "title": title,
                    "vault_ids": vault_ids,
                    "checkpoint_id": checkpoint_id,
                    "checkpoint_restore_config": checkpoint_restore_config,
                }
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=Session,
        )

    def retrieve(
        self,
        session_id: str,
        *,
        sandbox_id: str | NotGiven = NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> Session:
        if not session_id:
            raise ValueError("session_id is required")
        return self._get(
            f"{_PREFIX}/{session_id}",
            options=make_request_options(
                query={"sandbox.sandbox_id": sandbox_id} if isinstance(sandbox_id, str) else None,
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=Session,
        )

    def list(
        self,
        *,
        sandbox_id: str | NotGiven = NOT_GIVEN,
        sandbox_instance_id: str | NotGiven = NOT_GIVEN,
        include_archived: bool | NotGiven = NOT_GIVEN,
        agent_id=NOT_GIVEN,
        agent_version=NOT_GIVEN,
        created_at_gt=NOT_GIVEN,
        created_at_gte=NOT_GIVEN,
        created_at_lt=NOT_GIVEN,
        created_at_lte=NOT_GIVEN,
        limit=NOT_GIVEN,
        memory_store_id=NOT_GIVEN,
        order: Optional[ListSessionsOrder] | NotGiven = NOT_GIVEN,
        page=NOT_GIVEN,
        status: Optional[List[SessionStatus]] | NotGiven = NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> ListSessionsResponse:
        return self._get(
            _PREFIX,
            options=make_request_options(
                query=_list_query(
                    sandbox_id=sandbox_id,
                    sandbox_instance_id=sandbox_instance_id,
                    include_archived=include_archived,
                    agent_id=agent_id,
                    agent_version=agent_version,
                    created_at_gt=created_at_gt,
                    created_at_gte=created_at_gte,
                    created_at_lt=created_at_lt,
                    created_at_lte=created_at_lte,
                    limit=limit,
                    memory_store_id=memory_store_id,
                    order=order,
                    page=page,
                    status=status,
                ),
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=ListSessionsResponse,
        )

    def update(
        self,
        session_id: str,
        *,
        sandbox: SandboxBinding | dict | NotGiven = NOT_GIVEN,
        tags=NOT_GIVEN,
        title=NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> Session:
        if not session_id:
            raise ValueError("session_id is required")
        return self._post(
            f"{_PREFIX}/{session_id}",
            body=dump_body({"tags": tags, "title": title, "sandbox": sandbox}),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=Session,
        )

    def upgrade(
        self,
        session_id: str,
        *,
        agent: Optional[AgentWithUpgrades] | NotGiven = NOT_GIVEN,
        environment: Optional[EnvironmentWithUpgrades] | NotGiven = NOT_GIVEN,
        vault_ids: Optional[List[str]] | NotGiven = NOT_GIVEN,
        initial_events: Optional[List[ManagedAgentsEventParams]] | NotGiven = NOT_GIVEN,
        sandbox: SandboxBinding | dict | NotGiven = NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> Session:
        """Upgrade an existing Session's runtime configuration.

        Provide ``agent``, ``environment``, ``vault_ids``, or ``sandbox``.
        Pass the current sandbox ID alone to read the existing binding.
        To move a Loop session, pass only the target sandbox binding and
        poll the session until it is idle with that target ID.
        Agent and environment IDs must match the current Session.
        Agent array fields use whole-list replacement semantics: an explicit
        ``[]`` clears the list, while an omitted field keeps its current value.
        ``vault_ids`` may only refresh the currently bound set; it cannot
        change that set. An omitted or zero agent version keeps the current
        snapshot rather than selecting the latest version. Self-hosted
        environments reject runtime config overrides other than ``config.type``.
        """
        if not session_id:
            raise ValueError("session_id is required")
        return self._post(
            f"{_PREFIX}/{session_id}/upgrades",
            body=dump_body(
                {
                    "agent": agent,
                    "environment": environment,
                    "vault_ids": vault_ids,
                    "sandbox": sandbox,
                    "initial_events": initial_events,
                }
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=Session,
        )

    def delete(
        self, session_id: str, *, extra_headers=None, extra_query=None, extra_body=None, timeout=None
    ) -> DeleteSessionResponse:
        if not session_id:
            raise ValueError("session_id is required")
        return self._delete(
            f"{_PREFIX}/{session_id}",
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=DeleteSessionResponse,
        )

    def archive(
        self,
        session_id: str,
        *,
        request: ArchiveSessionRequest | dict | None = None,
        extra_headers=None,
        extra_query=None,
        timeout=None,
    ) -> Session:
        """Archive the session with an optional sandbox binding assertion."""
        body = request.to_dict(mode="json") if isinstance(request, ArchiveSessionRequest) else request
        if not session_id:
            raise ValueError("session_id is required")
        return self._post(
            f"{_PREFIX}/{quote(session_id, safe='')}/archive",
            # Raw empty bytes bypass the client's default empty JSON object.
            body=b"" if body is None else body,  # type: ignore[arg-type]
            options=make_request_options(extra_headers=extra_headers, extra_query=extra_query, timeout=timeout),
            cast_to=Session,
        )


class AsyncSessions(AsyncSessionFork):
    @cached_property
    def resources(self) -> AsyncSessionResources:
        return AsyncSessionResources(self._client)

    @cached_property
    def events(self) -> AsyncSessionEvents:
        return AsyncSessionEvents(self._client)

    @cached_property
    def threads(self) -> AsyncSessionThreads:
        return AsyncSessionThreads(self._client)

    async def create(
        self,
        *,
        agent: Optional[AgentIdentifier] | NotGiven = NOT_GIVEN,
        environment_id: Optional[str] | NotGiven = NOT_GIVEN,
        tags=NOT_GIVEN,
        resources=NOT_GIVEN,
        title=NOT_GIVEN,
        vault_ids=NOT_GIVEN,
        checkpoint_id=NOT_GIVEN,
        checkpoint_restore_config=NOT_GIVEN,
        sandbox: SandboxBinding | dict | NotGiven = NOT_GIVEN,
        sandbox_instance_id: str | NotGiven = NOT_GIVEN,
        initial_events: SessionInitialEvents | NotGiven = NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> Session:
        return await self._post(
            _PREFIX,
            body=dump_body(
                {
                    "agent": agent,
                    "environment_id": environment_id,
                    "tags": tags,
                    "resources": resources,
                    "initial_events": initial_events,
                    "sandbox_instance_id": sandbox_instance_id,
                    "sandbox": sandbox,
                    "title": title,
                    "vault_ids": vault_ids,
                    "checkpoint_id": checkpoint_id,
                    "checkpoint_restore_config": checkpoint_restore_config,
                }
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=Session,
        )

    async def retrieve(
        self,
        session_id: str,
        *,
        sandbox_id: str | NotGiven = NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> Session:
        if not session_id:
            raise ValueError("session_id is required")
        return await self._get(
            f"{_PREFIX}/{session_id}",
            options=make_request_options(
                query={"sandbox.sandbox_id": sandbox_id} if isinstance(sandbox_id, str) else None,
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=Session,
        )

    async def list(
        self,
        *,
        sandbox_id: str | NotGiven = NOT_GIVEN,
        sandbox_instance_id: str | NotGiven = NOT_GIVEN,
        include_archived: bool | NotGiven = NOT_GIVEN,
        agent_id=NOT_GIVEN,
        agent_version=NOT_GIVEN,
        created_at_gt=NOT_GIVEN,
        created_at_gte=NOT_GIVEN,
        created_at_lt=NOT_GIVEN,
        created_at_lte=NOT_GIVEN,
        limit=NOT_GIVEN,
        memory_store_id=NOT_GIVEN,
        order=NOT_GIVEN,
        page=NOT_GIVEN,
        status=NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> ListSessionsResponse:
        return await self._get(
            _PREFIX,
            options=make_request_options(
                query=_list_query(
                    sandbox_id=sandbox_id,
                    sandbox_instance_id=sandbox_instance_id,
                    include_archived=include_archived,
                    agent_id=agent_id,
                    agent_version=agent_version,
                    created_at_gt=created_at_gt,
                    created_at_gte=created_at_gte,
                    created_at_lt=created_at_lt,
                    created_at_lte=created_at_lte,
                    limit=limit,
                    memory_store_id=memory_store_id,
                    order=order,
                    page=page,
                    status=status,
                ),
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
            ),
            cast_to=ListSessionsResponse,
        )

    async def update(
        self,
        session_id: str,
        *,
        sandbox: SandboxBinding | dict | NotGiven = NOT_GIVEN,
        tags=NOT_GIVEN,
        title=NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> Session:
        if not session_id:
            raise ValueError("session_id is required")
        return await self._post(
            f"{_PREFIX}/{session_id}",
            body=dump_body({"tags": tags, "title": title, "sandbox": sandbox}),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=Session,
        )

    async def upgrade(
        self,
        session_id: str,
        *,
        agent: Optional[AgentWithUpgrades] | NotGiven = NOT_GIVEN,
        environment: Optional[EnvironmentWithUpgrades] | NotGiven = NOT_GIVEN,
        vault_ids: Optional[List[str]] | NotGiven = NOT_GIVEN,
        initial_events: Optional[List[ManagedAgentsEventParams]] | NotGiven = NOT_GIVEN,
        sandbox: SandboxBinding | dict | NotGiven = NOT_GIVEN,
        extra_headers=None,
        extra_query=None,
        extra_body=None,
        timeout=None,
    ) -> Session:
        """Upgrade an existing Session's runtime configuration.

        Provide ``agent``, ``environment``, ``vault_ids``, or ``sandbox``.
        Pass the current sandbox ID alone to read the existing binding.
        To move a Loop session, pass only the target sandbox binding and
        poll the session until it is idle with that target ID.
        Agent and environment IDs must match the current Session.
        Agent array fields use whole-list replacement semantics: an explicit
        ``[]`` clears the list, while an omitted field keeps its current value.
        ``vault_ids`` may only refresh the currently bound set; it cannot
        change that set. An omitted or zero agent version keeps the current
        snapshot rather than selecting the latest version. Self-hosted
        environments reject runtime config overrides other than ``config.type``.
        """
        if not session_id:
            raise ValueError("session_id is required")
        return await self._post(
            f"{_PREFIX}/{session_id}/upgrades",
            body=dump_body(
                {
                    "agent": agent,
                    "environment": environment,
                    "vault_ids": vault_ids,
                    "sandbox": sandbox,
                    "initial_events": initial_events,
                }
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=Session,
        )

    async def delete(
        self, session_id: str, *, extra_headers=None, extra_query=None, extra_body=None, timeout=None
    ) -> DeleteSessionResponse:
        if not session_id:
            raise ValueError("session_id is required")
        return await self._delete(
            f"{_PREFIX}/{session_id}",
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=DeleteSessionResponse,
        )

    async def archive(
        self,
        session_id: str,
        *,
        request: ArchiveSessionRequest | dict | None = None,
        extra_headers=None,
        extra_query=None,
        timeout=None,
    ) -> Session:
        """Archive the session with an optional sandbox binding assertion."""
        body = request.to_dict(mode="json") if isinstance(request, ArchiveSessionRequest) else request
        if not session_id:
            raise ValueError("session_id is required")
        return await self._post(
            f"{_PREFIX}/{quote(session_id, safe='')}/archive",
            # Raw empty bytes bypass the client's default empty JSON object.
            body=b"" if body is None else body,  # type: ignore[arg-type]
            options=make_request_options(extra_headers=extra_headers, extra_query=extra_query, timeout=timeout),
            cast_to=Session,
        )
