"""Check recorded stream events. No scheduler, network or device implementation."""
from collections import deque


def check_stream(spec, refs):
    from model import payload, require, shape
    shape(spec, "profiles capacity instances limit deadline_ms recovery payload")
    require(spec["profiles"] in (["bounded@1", "monotonic@1", "stream@1"],
                                 ["bounded@1", "stream@1", "virtual@1"]), "E_PROFILE")
    for field in ("capacity", "instances", "limit", "deadline_ms"):
        require(type(spec[field]) is int and 1 <= spec[field] <= 65536, "E_STREAM_BOUND")
    require(spec["limit"] >= 4, "E_STREAM_LIMIT")
    require(spec["recovery"] in ("retain", "discard"), "E_RECOVERY")
    payload(spec["payload"], refs)


def verify_stream(bundle, module, name, rows):
    from model import NAME, match, number, payload, require, shape, validate
    validate(bundle)
    streams = bundle["modules"].get(module, {}).get("streams", {})
    require(name in streams, "E_STREAM")
    spec = streams[name]
    refs = {key + "/" + alias: tuple(number(t[k]) for k in ("min", "max", "step"))
            for key, mod in bundle["modules"].items() for alias, t in mod["types"].items()}
    require(type(rows) is list and 0 < len(rows) <= spec["limit"], "E_STREAM_LIMIT")
    active, closed = {}, set()
    now = lost = delivered = blocked = 0
    for row in rows:
        require(type(row) is dict, "E_ROW")
        event = row.get("event")
        fields = "instance at_ms event role"
        if event == "offer":
            fields += " seq value"
        elif event in ("consume", "expired"):
            fields += " seq"
        shape(row, fields)
        key = row["instance"]
        match(NAME, key)
        require(type(row["at_ms"]) is int and now <= row["at_ms"] < 2**63, "E_CLOCK")
        now = row["at_ms"]
        require(row["role"] == ("consumer" if event == "consume" else "provider"), "E_ROLE")
        if "seq" in row:
            require(type(row["seq"]) is int and row["seq"] >= 0, "E_SEQUENCE")
        if event == "open":
            require(key not in active and key not in closed and
                    len(active) < spec["instances"], "E_INSTANCE")
            active[key] = dict(queue=deque(), seq=0, offline=False)
            continue
        require(key in active, "E_INSTANCE")
        state = active[key]
        queue = state["queue"]
        if event == "recover":
            require(state["offline"], "E_RECOVERY")
            state["offline"] = False
            continue
        require(not state["offline"], "E_OFFLINE")
        if event == "disconnect":
            state["offline"] = True
            if spec["recovery"] == "discard":
                lost += len(queue)
                queue.clear()
        elif event == "offer":
            require(len(queue) < spec["capacity"], "E_BACKPRESSURE")
            require(row["seq"] == state["seq"], "E_SEQUENCE")
            payload(spec["payload"], refs, row["value"], True)
            queue.append((state["seq"], now))
            state["seq"] += 1
        elif event == "blocked":
            require(len(queue) == spec["capacity"], "E_BACKPRESSURE")
            blocked += 1
        elif event in ("consume", "expired"):
            require(queue and row["seq"] == queue[0][0], "E_FIFO")
            late = now - queue.popleft()[1] > spec["deadline_ms"]
            require(late == (event == "expired"), "E_TIME")
            lost += int(late)
            delivered += int(not late)
        elif event == "close":
            require(not queue, "E_PENDING")
            closed.add(key)
            del active[key]
        else:
            raise ValueError("E_EVENT")
    require(not active, "E_INCOMPLETE")
    return dict(instances=len(closed), delivered=delivered, lost=lost, blocked=blocked)
