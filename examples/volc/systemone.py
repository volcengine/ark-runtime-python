# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0

import os

from arkruntime import Ark

with Ark.volc() as client:
    result = client.systemone.evaluate(
        model=os.environ["ARK_MODEL"],
        state="The cup is broken.",
        questions={"damaged": {"type": "noul", "instructions": "Is the cup damaged?"}},
        extra_headers={"ark-beta-systemone-api": "true"},
    )
    print(result.answers)
    # Identical to the X-Request-Id response header.
    print("Request ID:", result.id)
    details = result.usage.input_tokens_details
    print("Input tokens:", result.usage.input_tokens, "of which cached:", details.cached_tokens)
