# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0

"""Call Seed World realtime HTTP APIs with ARK_API_KEY and optional ARK_BASE_URL.

For create-world set ARK_SEED_WORLD_MODEL and optionally ARK_SEED_WORLD_PROMPT.
Use ARK_SEED_WORLD_ID for get-world, create-session, and delete-world. Create a
Session after get-world reports succeeded. Use ARK_SEED_WORLD_SESSION_ID for
get-session. The example prints the Session ID without exposing its RTC token.
"""

from __future__ import annotations

import argparse
import os

from arkruntime import Ark
from arkruntime.types.seed_world import CreateSeedWorldRequestParam


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "operation", choices=["create-world", "get-world", "delete-world", "create-session", "get-session"]
    )
    operation = parser.parse_args().operation
    base_url = os.environ.get("ARK_BASE_URL")
    client_options = {"base_url": base_url} if base_url else {}

    with Ark.volc(api_key=os.environ["ARK_API_KEY"], **client_options) as client:
        seed_world = client.seed_world
        if operation == "create-world":
            request: CreateSeedWorldRequestParam = {
                "model": os.environ["ARK_SEED_WORLD_MODEL"],
                "content": [
                    {"type": "text", "text": os.environ.get("ARK_SEED_WORLD_PROMPT", "Explore a sunlit garden.")}
                ],
            }
            print(seed_world.worlds.create(**request).world_id)
        elif operation == "get-world":
            world = seed_world.worlds.get(os.environ["ARK_SEED_WORLD_ID"])
            print(world.world_id, world.status.value)
        elif operation == "delete-world":
            world_id = os.environ["ARK_SEED_WORLD_ID"]
            seed_world.worlds.delete(world_id)
            print("Deleted", world_id)
        elif operation == "create-session":
            session = seed_world.sessions.create(world_id=os.environ["ARK_SEED_WORLD_ID"])
            print(session.session_id)
        else:
            session_state = seed_world.sessions.get(os.environ["ARK_SEED_WORLD_SESSION_ID"])
            print(session_state.session_id, session_state.status.value)


if __name__ == "__main__":
    main()
