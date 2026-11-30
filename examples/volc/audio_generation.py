# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: Apache-2.0

"""Run one audio generation request (may incur charges).

Set ARK_API_KEY and ARK_AUDIO_MODEL to your credentials and enabled model/endpoint.
Set AUDIO_URL for reference/separation, or VIDEO_URL for dubbing.

    python examples/volc/audio_generation.py --scene reference
    python examples/volc/audio_generation.py --scene separation
    python examples/volc/audio_generation.py --scene dubbing --async

URLs must be accessible to the service. No media is uploaded by this script.
"""

from __future__ import annotations

import argparse
import asyncio
import os

from arkruntime import Ark, AsyncArk
from arkruntime.types.audio_generation import AudioRole, Include, OutputFormat, TargetLanguage, VideoRole
from arkruntime.types.audio_generation.audio_generation_request_param import AudioGenerationRequestParam


def build_request(scene: str) -> AudioGenerationRequestParam:
    model = os.environ["ARK_AUDIO_MODEL"]
    if scene == "dubbing":
        return {
            "model": model,
            "content": [
                {
                    "type": "video_url",
                    "video_url": {"url": os.environ["VIDEO_URL"]},
                    "role": VideoRole.dubbing_video,
                }
            ],
            "dubbing_config": {"target_language": TargetLanguage.en},
            "include": [Include.video_url, Include.subtitles_srt, Include.subtitles_source_srt],
        }

    separation = scene == "separation"
    return {
        "model": model,
        "content": [
            {
                "type": "text",
                "text": "Separate speech and background music." if separation else "Read this sentence aloud.",
            },
            {
                "type": "audio_url",
                "audio_url": {"url": os.environ["AUDIO_URL"]},
                "role": AudioRole.separate_audio if separation else AudioRole.reference_audio,
            },
        ],
        "output_format": OutputFormat.wav,
    }


async def async_main(body: AudioGenerationRequestParam) -> None:
    async with AsyncArk.volc(api_key=os.environ["ARK_API_KEY"], timeout=600.0) as client:
        response = await client.audio_generation.create(**body)
        print(response.model_dump_json(indent=2, exclude_unset=True))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", choices=["reference", "separation", "dubbing"], required=True)
    parser.add_argument("--async", dest="use_async", action="store_true")
    args = parser.parse_args()
    body = build_request(args.scene)
    if args.use_async:
        asyncio.run(async_main(body))
    else:
        with Ark.volc(api_key=os.environ["ARK_API_KEY"], timeout=600.0) as client:
            response = client.audio_generation.create(**body)
            print(response.model_dump_json(indent=2, exclude_unset=True))


if __name__ == "__main__":
    main()
