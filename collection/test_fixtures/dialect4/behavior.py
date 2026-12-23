"""Non-normative fixtures for cooperative study and bounded synthetic sample series.

These are caller-driven, in-memory engineering primitives, not vehicle control,
runtime transport, hardware scheduling or deployment mechanisms.
"""
from __future__ import annotations

import copy
from model import Contract, ModelError, require, ACTION_TRANSITIONS


class StudyAction:
    def __init__(self, provider, name="analyze_batch"):
        self.provider = provider
        self.contract = provider.contract
        self.name = name
        d = self.contract.declaration()["interactions"].get(name)
        require(d is not None and d["interaction"] == "local_action", "not a study action")
        self.state = "idle"
        self._goal = []
        self._results = []
        self.error = None

    def _move(self, trigger):
        allowed = ACTION_TRANSITIONS[self.state]
        require(trigger in allowed, "invalid state transition")
        self.state = allowed[trigger]

    def start(self, goal):
        require(self.state == "idle", "invalid state transition")
        self.contract.action_value(self.name, "goal", goal)
        require(bool(goal), "empty_samples")
        labels = [case["label"] for case in goal]
        require(all(label and label.strip() == label for label in labels), "invalid_input")
        require(len(set(labels)) == len(labels), "duplicate_label")
        self._goal = copy.deepcopy(goal)
        self._move("start")
        return self.feedback()

    def feedback(self):
        value = {"completed":str(len(self._results)), "total":str(len(self._goal))}
        return self.contract.action_value(self.name, "feedback", value)

    def step(self):
        require(self.state == "running", "invalid state transition")
        case = self._goal[len(self._results)]
        try:
            result = self.provider.invoke("summarize", case["data"])
            self._results.append({"label":case["label"],"summary":result})
            if len(self._results) == len(self._goal):
                self.contract.action_value(self.name, "result", self._results)
                self._move("complete")
        except ModelError as exc:
            self.error = str(exc)
            self._move("fail")
            raise
        return self.feedback()

    def cancel(self):
        self._move("cancel")

    def result(self):
        require(self.state == "succeeded", "result unavailable")
        return self.contract.action_value(self.name, "result", copy.deepcopy(self._results))

    def reset(self):
        self._move("reset")
        self._goal, self._results, self.error = [], [], None


class SampleSeries:
    """Bounded immutable-by-copy local sample storage, insertion order only."""

    def __init__(self, contract: Contract, name: str):
        d = contract.declaration()["interactions"].get(name)
        require(d is not None and d["interaction"] == "sample_series", "not a sample series")
        self.contract, self.name, self.capacity = contract, name, d["capacity"]
        self._samples = []
        self.closed = False

    def append(self, value):
        require(not self.closed, "series closed")
        require(len(self._samples) < self.capacity, "series full")
        self.contract.series_sample(self.name, value)
        self._samples.append(copy.deepcopy(value))
        return len(self._samples) - 1

    def page(self, offset, limit):
        require(type(offset) is int and 0 <= offset <= len(self._samples), "invalid offset")
        require(type(limit) is int and 1 <= limit <= self.capacity, "invalid page limit")
        end = min(offset+limit, len(self._samples))
        return {"samples":copy.deepcopy(self._samples[offset:end]),"next_offset":end,
                "end":self.closed and end == len(self._samples)}

    def close(self):
        self.closed = True
