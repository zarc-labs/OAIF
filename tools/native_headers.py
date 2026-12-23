#!/usr/bin/env python3
"""Fetch and verify the native test headers the consolidated CI job exports, for local runs.

.github/workflows/verify.yml downloads the pinned upstream headers named by
``tools/native_pins.py``, checks each file against the SHA-256 and byte count the record holds, and
exports four environment variables -- ``OAIF_ORT_INCLUDE``, ``OAIF_ORT_LIB``,
``OAIF_ARROW_INCLUDE`` and ``OAIF_FMI_INCLUDE`` -- before the suite runs. Off-CI those variables
are absent, so the native header legs of the suite skip with a recorded reason instead of failing
as if a slice were broken. This script reproduces the CI fetch on any host with network access:
it reads the same records the workflow reads (no URL, digest or byte count is restated here),
downloads each pinned file into a cache directory, verifies it against the record, and prints the
export lines to source. With those lines exported, the header legs execute against the same bytes
CI compiles against; without them they skip, visibly, with the reason on the record.

Usage::

    python tools/native_headers.py               # fetch/verify, then print the export lines
    python tools/native_headers.py --root DIR    # cache directory (default: the system temp
                                                  # directory's ``oaif-native-headers``)

A file already present and matching its record is kept, so repeat runs are cheap. A file that
still fails its record after one re-fetch is refused: a header that moved at its tag is a finding
about the record, never something to paper over. ``OAIF_ORT_LIB`` is resolved the way the workflow
resolves it -- through the record's ``library_glob`` under the installed ``onnxruntime`` package --
and is omitted from the printed lines when the installed wheel carries no match, because the suite
then falls back to ``ctypes.util.find_library``.
"""
import argparse
import hashlib
import sys
import tempfile
import urllib.request
from pathlib import Path

# The records live in the package beside this script's parent directory, and the script is run from
# wherever the reader stands, so the repository root is put on the path before the import.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.native_pins import ARROW_C_SDK_INPUT, FMI3_SDK_INPUT, ONNXRUNTIME_SDK_INPUT

RETRIES = 3
TIMEOUT_SECONDS = 60


def _fetch(url, target):
    """Download ``url`` into ``target``, retrying transient failures the way the workflow does."""
    if not url.startswith("https://"):
        raise SystemExit(f"OAIF refusing to fetch {url}: only https sources are fetched")
    last = None
    for _ in range(RETRIES):
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as response:
                data = response.read()
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            return
        except Exception as exc:
            last = exc
    raise SystemExit(f"OAIF could not fetch {url} into {target} after {RETRIES} attempts: {last}")


def _verified(name, url, digest, size, target):
    """One pinned file: keep a matching local copy, fetch and verify otherwise, refuse a mismatch."""
    if target.is_file():
        data = target.read_bytes()
        if hashlib.sha256(data).hexdigest() == digest and len(data) == size:
            print(f"OAIF keeping the verified {name} ({size} bytes {digest})")
            return
        print(f"OAIF re-fetching {name}: the local copy is not the record's bytes")
    _fetch(url, target)
    data = target.read_bytes()
    observed = hashlib.sha256(data).hexdigest()
    if observed != digest or len(data) != size:
        raise SystemExit(f"OAIF {name} from {url} is {observed} over {len(data)} bytes, "
                         f"tools/native_pins.py records {digest} over {size}")
    print(f"OAIF fetched and verified {name} ({size} bytes {digest})")


def _ort_rows():
    """The ONNX Runtime header and the siblings it quotes, as (name, url, sha256, bytes) rows."""
    record = ONNXRUNTIME_SDK_INPUT
    rows = [(record["header_name"], record["header_url"],
             record["header_sha256"], record["header_bytes"])]
    rows += [(name, row["url"], row["sha256"], row["bytes"])
             for name, row in sorted(record["include_siblings"].items())]
    return rows


def _header_rows(record):
    """One native-header record's rows, as (path, url, sha256, bytes) triples."""
    return [(path, row["url"], row["sha256"], row["bytes"])
            for path, row in sorted(record["headers"].items())]


def _ort_library():
    """The native library the record globs for, resolved the way verify.yml resolves it."""
    from importlib.util import find_spec
    record = ONNXRUNTIME_SDK_INPUT
    spec = find_spec(record["distribution"])
    if spec is None or not spec.origin:
        return None
    capi = Path(spec.origin).parent / "capi"
    matches = sorted(capi.glob(record["library_glob"])) if capi.is_dir() else []
    return str(matches[0]) if matches else None


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fetch the CI-exported native test headers.")
    parser.add_argument("--root", type=Path,
                        default=Path(tempfile.gettempdir()) / "oaif-native-headers",
                        help="cache directory for the fetched headers")
    args = parser.parse_args(argv)
    root = args.root
    ort_root = root / "oaif-ort"
    for name, url, digest, size in _ort_rows():
        _verified(name, url, digest, size, ort_root / name)
    exports = [f"OAIF_ORT_INCLUDE={ort_root}"]
    library = _ort_library()
    if library:
        exports.append(f"OAIF_ORT_LIB={library}")
    for record in (ARROW_C_SDK_INPUT, FMI3_SDK_INPUT):
        header_root = root / record["include_dir"]
        for path, url, digest, size in _header_rows(record):
            _verified(path, url, digest, size, header_root / path)
        exports.append(f"{record['include_env']}={header_root}")
    print()
    print("# Source these (sh/bash; in PowerShell set $env:NAME='value' for each line):")
    for line in exports:
        print(f"export {line}")
    if not library:
        print("# OAIF_ORT_LIB is not printed: the installed onnxruntime wheel carries no "
              f"{ONNXRUNTIME_SDK_INPUT['library_glob']}; the suite falls back to "
              "ctypes.util.find_library.")
    return 0


if __name__ == "__main__":
    sys.exit(main())