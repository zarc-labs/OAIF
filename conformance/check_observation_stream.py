# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Python companion to conformance/check_observation_stream.mjs (Programme D observation-stream).

Runs the same review-only vectors through the Python mirrors of the observation-stream
models. Draft, non-normative; no product dependencies. Run from the repository
root: python -m conformance.check_observation_stream
"""
import copy
import json
from pathlib import Path

from metamodel.epoch_model import admit as admit_stream
from conformance.observation_extensions import admit as admit_extension

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    return json.loads((ROOT / "test-vectors" / name).read_text(encoding="utf-8"))


def run():
    stream = _load("d04-epoch-stream-v1.json")
    assert stream["status"] == "REVIEW_ONLY"
    assert stream["vectors"]
    stream_ids = set()
    for vector in stream["vectors"]:
        assert isinstance(vector["expected"], dict)
        assert vector["id"] not in stream_ids, vector["id"]
        stream_ids.add(vector["id"])
        before = copy.deepcopy(vector["document"])
        actual = admit_stream(vector["document"])
        assert actual == vector["expected"], (vector["id"], actual)
        assert vector["document"] == before, vector["id"] + ": mutation"
    print("observation-stream stream review vectors passed: " + str(len(stream_ids)))

    extension = _load("d04-observation-provenance-v1.json")
    assert extension["status"] == "REVIEW_ONLY"
    assert extension["vectors"]
    extension_ids = set()
    for vector in extension["vectors"]:
        assert isinstance(vector["expected"], dict)
        assert vector["id"] not in extension_ids, vector["id"]
        extension_ids.add(vector["id"])
        before = copy.deepcopy(vector["record"])
        actual = admit_extension(vector["record"])
        assert actual == vector["expected"], (vector["id"], actual)
        assert vector["record"] == before, vector["id"] + ": mutation"
    print("observation-stream envelope extension review vectors passed: " + str(len(extension_ids)))
    print("observation-stream total review vectors passed: " + str(len(stream_ids) + len(extension_ids)))


if __name__ == "__main__":
    run()