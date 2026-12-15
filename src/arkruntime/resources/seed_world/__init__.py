# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from ..._compat import cached_property
from ..._resource import AsyncAPIResource, SyncAPIResource
from .sessions import AsyncSessions, Sessions
from .worlds import AsyncWorlds, Worlds

__all__ = [
    "SeedWorld",
    "AsyncSeedWorld",
    "Worlds",
    "AsyncWorlds",
    "Sessions",
    "AsyncSessions",
]


class SeedWorld(SyncAPIResource):
    @cached_property
    def worlds(self) -> Worlds:
        return Worlds(self._client)

    @cached_property
    def sessions(self) -> Sessions:
        return Sessions(self._client)


class AsyncSeedWorld(AsyncAPIResource):
    @cached_property
    def worlds(self) -> AsyncWorlds:
        return AsyncWorlds(self._client)

    @cached_property
    def sessions(self) -> AsyncSessions:
        return AsyncSessions(self._client)
