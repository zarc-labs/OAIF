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

The Arrow C Data and FMI 3 records below carry the same discipline for the two native inputs that
have no requirement row to couple to. They exist because those digests were written out twice — once
in the workflow step that fetches and checksums them and once in the test that re-checks what the
peer compiled against — and two hand-written copies of one digest agree only while nobody edits
one. tests/test_native_additional.py reads them from here and refuses any restatement elsewhere in
the tree that disagrees with the record.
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

# The Arrow C Data Interface header the arrow_c_data_u32 peer compiles against. Source: the
# apache/arrow tag named by ``revision``. ``header_sha256`` and ``header_bytes`` were measured on
# the fetched cpp/src/arrow/c/abi.h at that tag, on 2026-12-20: 7917 bytes over the digest below.
#
# This record is deliberately NOT keyed to the pyarrow requirement row. requirements-verification.txt
# pins a pyarrow release, and the wheel does ship its own copy of this header, but the peer compiles
# against the tag named here and never against the installed wheel, so the two move independently.
# Coupling the record to the wheel version would name a source the slice does not read, which is the
# same drift this module exists to refuse in the other direction. ``include_path`` is the location
# under the include root the runner exports, because the peer is compiled with -I at that root and
# the header is reached through it rather than by name.
ARROW_C_DATA_HEADER_INPUT = {
    "revision": "apache-arrow-18.1.0",
    "header_name": "abi.h",
    "include_path": "arrow/c/abi.h",
    "header_url": ("https://raw.githubusercontent.com/apache/arrow/"
                   "apache-arrow-18.1.0/cpp/src/arrow/c/abi.h"),
    "header_sha256": "66885692a1e84c178820662cda2bf654b2fc2381b994ff0c01681bb6958a2d53",
    "header_bytes": 7917,
    "include_variable": "OAIF_ARROW_INCLUDE",
}

# The three FMI 3 header files the fmi3_cs_u32 peer compiles against. Source: the modelica/
# fmi-standard tag named by ``revision``. Each digest and byte count below was measured on the
# fetched header at that tag on 2026-12-20.
#
# These headers are a vendored specification surface, not a distribution: no requirement row names
# them and no wheel carries them, so unlike the ONNX record there is no installed pin to couple
# this to. The record is the whole of the authority, and it says so rather than borrowing a
# version coupling it does not have.
FMI3_HEADER_INPUT = {
    "revision": "v3.0.2",
    "url_base": "https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/headers/",
    "include_variable": "OAIF_FMI_INCLUDE",
    "headers": {
        "fmi3Functions.h": {
            "sha256": "038358fb0209c3547fe8c6f03b80582960c93ce0a7d342b0d9348c8ce6137784",
            "bytes": 16262,
        },
        "fmi3FunctionTypes.h": {
            "sha256": "d247d1c5fbf58e32379f1d38e7f73990709e0501fc4a9b3901ce3f9638503a0f",
            "bytes": 30058,
        },
        "fmi3PlatformTypes.h": {
            "sha256": "1aa81efddeb84b0d9425f9226969525bd034cb63848c086b6696655179500616",
            "bytes": 4251,
        },
    },
}
