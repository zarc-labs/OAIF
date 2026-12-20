"""One record per externally sourced test input the native campaign fetches at run time.

Nothing here ships in an OAIF artifact: these are the bytes the verification environment downloads
from an upstream tag, verifies, and compiles against. They live in one module because the same
facts are needed twice per run — by the workflow step that fetches and verifies the file, and by
the test that re-checks what it actually compiled against — and a value restated in two places can
be made to agree only by hand. With one record, a reviewer reading the digest here reads the digest
the runner enforces.

Each header input is a *pinned upstream revision*, so the record is keyed by nothing: it holds the
exact version it describes. A version bump is a migration of the whole row, and the gate in
tests/test_native_bindings.py refuses a record whose version has stopped agreeing with the
requirement pin the CI install reads, which is what keeps the row from being moved on its own.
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
    "library_glob": "libonnxruntime.so.1.32*",
    # The pinned runtime's own reported version prefix, which the review peer compares against the
    # library it loaded. Carried as a prefix rather than a release so the comparison stays inside
    # the patch series the wheel belongs to.
    "version_prefix": "1.32.",
}
