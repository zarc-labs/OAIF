"""Run one typed, local OAIF study request as JSON. No runtime binding."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read_request(path: Path):
    # Bounded by the offline maximum case/measurement inventory and its value lengths.
    with path.open("rb") as stream:
        raw = stream.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        raise ValueError("input document too large")

    def unique(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = value
        return result

    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oaif-root", type=Path, default=HERE.parent.parent.parent)
    parser.add_argument("operation", choices=("convert", "summarize", "compare", "coverage", "analyze_batch"))
    parser.add_argument("request", type=Path)
    args = parser.parse_args(argv)
    sys.path.insert(0, str(args.oaif_root.resolve()))
    from engine import BatchStudy, StudyError, StudyService

    try:
        request = read_request(args.request)
        service = StudyService()
        if args.operation == "analyze_batch":
            session = BatchStudy(service)
            progress = [session.start(request)]
            while session.state == "running":
                progress.append(session.step())
            response = {"outcome": "succeeded", "result": session.result(), "progress": progress}
        else:
            response = {"outcome": "succeeded", "result": service.invoke(args.operation, request)}
    except StudyError as exc:
        response = {"outcome": "failed", "error": exc.code}
    except (OSError, UnicodeError, ValueError, RecursionError):
        response = {"outcome": "failed", "error": "invalid_input"}
    print(json.dumps(response, ensure_ascii=False, sort_keys=True))
    return 0 if response["outcome"] == "succeeded" else 2


if __name__ == "__main__":
    raise SystemExit(main())
