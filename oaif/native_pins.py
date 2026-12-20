"""One record per externally sourced test input the native campaign fetches at run time.

Nothing here ships in an OAIF artifact: these are the bytes the verification environment downloads
from an upstream tag, verifies, and compiles against. They live in one module because the same
facts are needed twice per run — by the workflow step that fetches and verifies the headers, and by
the test that re-checks what it actually compiled against — and a value restated in two places can
be made to agree only by hand. With one record, a reviewer reading the digest here reads the digest
the runner enforces.

Each header input is a *pinned upstream revision*, so the record is keyed by nothing: it holds the
exact version it describes. A version bump is a migration of the whole row, and the gate in
tests/test_native_bindings.py refuses a record whose version has stopped agreeing with the
requirement pin the CI install reads, which is what keeps the row from being moved on its own.

Only the ONNX Runtime row has such a pin to be measured against. The two native-header records
below carry no ``distribution``/``version`` pair because nothing in the resolved environment names
the revision they hold: the Arrow C data header comes from an Apache Arrow release whose numbering
is not the ``pyarrow`` pin's series, and the FMI headers are a vendored specification surface rather
than a distribution. For those rows the digest *is* the authority naming the revision the reviewed
slices were written against, so each row records the upstream tag its own URL reads under
``revision`` — a fact a reader can check against the URL, and not a version anyone could mistake for
an install pin. The gate in tests/test_native_additional.py holds those digests to one copy too.
"""

# The ONNX Runtime public C API header the pinned wheel does not ship, and the library name the
# pinned wheel installs beside it. Source: the microsoft/onnxruntime tag named by ``version``.
# ``header_sha256`` and ``header_bytes`` were measured on that tag's onnxruntime_c_api.h, and
# ``library_glob`` is the shared object the manylinux wheel carries under onnxruntime/capi.
ONNXRUNTIME_SDK_INPUT = {
    "distribution": "onnxruntime",
    "version": "1.32.0",
    "header_name": "onnxruntime_c_api.h",
    "header_url": ("https://raw.githubusercontent.com/microsoft/onnxruntime/"
                   "v1.32.0/include/onnxruntime/core/session/onnxruntime_c_api.h"),
    "header_sha256": "4a8df643e1667147db6a9de16570aac452cc17fb2423984530c964363d6ff5f8",
    "header_bytes": 433257,
    # The headers the public C API header includes by quoted path. 1.21 quoted none, so one fetched
    # file compiled; 1.32 quotes two, and a tree carrying only the first fails the peer compile with
    # the missing sibling named. Each row is measured from the tag, not from the release notes, and
    # the closure is re-derived at test time from the fetched header itself, so a release that quotes
    # a third sibling fails there rather than in a compile error nobody predicted.
    "include_siblings": {
        "onnxruntime_error_code.h": {
            "url": ("https://raw.githubusercontent.com/microsoft/onnxruntime/"
                    "v1.32.0/include/onnxruntime/core/session/onnxruntime_error_code.h"),
            "sha256": "5ce3b054e798eced8d14f5b86e98692fd33470463f96194ce0700a2d53dd8721",
            "bytes": 2775,
        },
        "onnxruntime_ep_c_api.h": {
            "url": ("https://raw.githubusercontent.com/microsoft/onnxruntime/"
                    "v1.32.0/include/onnxruntime/core/session/onnxruntime_ep_c_api.h"),
            "sha256": "7ca769301114baeb8cb7e0aed901b44a0b3726079fd908daada68fb47bd33bb2",
            "bytes": 169708,
        },
    },
    "library_glob": "libonnxruntime.so.1.32*",
    # The pinned runtime's own reported version prefix, which the review peer compares against the
    # library it loaded. Carried as a prefix rather than a release so the comparison stays inside
    # the patch series the wheel belongs to.
    "version_prefix": "1.32.",
}

# The Arrow C data interface header the Arrow slice compiles against. ``headers`` is keyed by the
# path the fetched file occupies under the exported include root, which is the spelling the peer's
# own ``#include <arrow/c/abi.h>`` line uses, and ``include_dir``/``include_env`` name the directory
# the fetch step writes and the variable it exports: the step that downloads and the test that
# re-checks what it compiled against then read one path from one record instead of each hard-coding
# it. ``sha256`` and ``bytes`` were measured on that tag's cpp/src/arrow/c/abi.h, which quotes only
# the system header <stdint.h>, so nothing is fetched beside it.
ARROW_C_SDK_INPUT = {
    "revision": "apache-arrow-18.1.0",
    "include_dir": "oaif-arrow",
    "include_env": "OAIF_ARROW_INCLUDE",
    "headers": {
        "arrow/c/abi.h": {
            "url": ("https://raw.githubusercontent.com/apache/arrow/"
                    "apache-arrow-18.1.0/cpp/src/arrow/c/abi.h"),
            "sha256": "66885692a1e84c178820662cda2bf654b2fc2381b994ff0c01681bb6958a2d53",
            "bytes": 7917,
        },
    },
}

# The three FMI 3 headers the co-simulation slice compiles against, which are one release of the
# specification surface: the peer includes <fmi3Functions.h>, that header includes the other two, and
# fmi3FunctionTypes.h includes fmi3PlatformTypes.h, so the reviewed closure is these three files and
# no requirement pins any of them. ``sha256`` and ``bytes`` were measured on fmi-standard's v3.0.2
# headers/ directory; the digest is what names the revision, so a header that moves at the tag fails
# the fetch step rather than testing a specification nobody reviewed.
FMI3_SDK_INPUT = {
    "revision": "v3.0.2",
    "include_dir": "oaif-fmi",
    "include_env": "OAIF_FMI_INCLUDE",
    "headers": {
        "fmi3Functions.h": {
            "url": ("https://raw.githubusercontent.com/modelica/fmi-standard/"
                    "v3.0.2/headers/fmi3Functions.h"),
            "sha256": "038358fb0209c3547fe8c6f03b80582960c93ce0a7d342b0d9348c8ce6137784",
            "bytes": 16262,
        },
        "fmi3FunctionTypes.h": {
            "url": ("https://raw.githubusercontent.com/modelica/fmi-standard/"
                    "v3.0.2/headers/fmi3FunctionTypes.h"),
            "sha256": "d247d1c5fbf58e32379f1d38e7f73990709e0501fc4a9b3901ce3f9638503a0f",
            "bytes": 30058,
        },
        "fmi3PlatformTypes.h": {
            "url": ("https://raw.githubusercontent.com/modelica/fmi-standard/"
                    "v3.0.2/headers/fmi3PlatformTypes.h"),
            "sha256": "1aa81efddeb84b0d9425f9226969525bd034cb63848c086b6696655179500616",
            "bytes": 4251,
        },
    },
}
