/* Original local review peer. Resolves the pinned public ONNX Runtime C API entry
 * point from the exact library file named by the verification environment, then
 * runs only the source-authored fixed graph; never loads an external user model.
 *
 * The library is opened at runtime by explicit path rather than recorded as a
 * link-time dependency. A shared object's SONAME is what its loader searches for,
 * and it is not necessarily the file name the SDK ships, so link-time resolution
 * would require a name the pinned package does not provide. */
#ifdef _WIN32
#include <windows.h>
#else
#include <dlfcn.h>
#endif
#include <onnxruntime_c_api.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#include <string.h>

typedef const OrtApiBase *(*OrtGetApiBaseFn)(void);

static const OrtApiBase *load_entry_point(const char *path) {
#ifdef _WIN32
    HMODULE module = LoadLibraryExA(path, NULL, LOAD_WITH_ALTERED_SEARCH_PATH);
    if (module == NULL) return NULL;
    OrtGetApiBaseFn entry = (OrtApiBaseFn)(void *)GetProcAddress(module, "OrtGetApiBase");
#else
    void *module = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (module == NULL) {
        fprintf(stderr, "ORT: %s\n", dlerror());
        return NULL;
    }
    OrtGetApiBaseFn entry = (OrtGetApiBaseFn)(void *)dlsym(module, "OrtGetApiBase");
#endif
    /* The symbol is the address of a function that returns the API table; calling
     * it is the only documented way to obtain that table. */
    return entry == NULL ? NULL : entry();
}

static const OrtApi *api;
static void check(OrtStatus *s) {
    if (s != NULL) {
        fprintf(stderr, "ORT: %s\n", api->GetErrorMessage(s));
        api->ReleaseStatus(s);
        exit(1);
    }
}
int main(int argc, char **argv) {
    if (argc != 5) return 2;
    const OrtApiBase *base = load_entry_point(argv[3]);
    if (base == NULL) return 8;
    /* The caller passes the version prefix of the runtime its environment pinned, so this peer
     * identifies the library it loaded without restating a release the repository already holds
     * in exactly one place. An empty prefix is refused rather than treated as a wildcard. */
    const size_t wanted = strlen(argv[4]);
    if (wanted == 0 || strncmp(base->GetVersionString(), argv[4], wanted) != 0) return 3;
    api = base->GetApi(ORT_API_VERSION);
    if (!api) return 4;
    char *end = NULL;
    unsigned long long parsed = strtoull(argv[2], &end, 10);
    if (!end || *end || parsed > UINT32_MAX) return 5;
    uint32_t input = (uint32_t)parsed;
    OrtEnv *env = NULL;
    OrtSessionOptions *options = NULL;
    OrtSession *session = NULL;
    OrtMemoryInfo *memory = NULL;
    OrtValue *x = NULL, *y = NULL;
    OrtTensorTypeAndShapeInfo *shape = NULL;
    check(api->CreateEnv(ORT_LOGGING_LEVEL_ERROR, "oaif_review", &env));
    check(api->CreateSessionOptions(&options));
    check(api->SetIntraOpNumThreads(options, 1));
    check(api->SetInterOpNumThreads(options, 1));
    check(api->CreateSession(env, argv[1], options, &session));
    check(api->CreateCpuMemoryInfo(OrtArenaAllocator, OrtMemTypeDefault, &memory));
    int64_t dims[] = {1};
    check(api->CreateTensorWithDataAsOrtValue(memory, &input, sizeof input, dims, 1,
          ONNX_TENSOR_ELEMENT_DATA_TYPE_UINT32, &x));
    const char *names[] = {"input"}, *outputs[] = {"output"};
    const OrtValue *inputs[] = {x};
    check(api->Run(session, NULL, names, inputs, 1, outputs, 1, &y));
    check(api->GetTensorTypeAndShape(y, &shape));
    ONNXTensorElementDataType dtype;
    size_t rank, count;
    check(api->GetTensorElementType(shape, &dtype));
    check(api->GetDimensionsCount(shape, &rank));
    check(api->GetTensorShapeElementCount(shape, &count));
    if (dtype != ONNX_TENSOR_ELEMENT_DATA_TYPE_UINT32 || rank != 1 || count != 1) return 6;
    int64_t output_dim = 0;
    check(api->GetDimensions(shape, &output_dim, 1));
    if (output_dim != 1) return 7;
    void *result = NULL;
    check(api->GetTensorMutableData(y, &result));
    printf("%" PRIu32 "\n", *(uint32_t *)result);
    api->ReleaseTensorTypeAndShapeInfo(shape);
    api->ReleaseValue(y); api->ReleaseValue(x);
    api->ReleaseMemoryInfo(memory);api->ReleaseSession(session);
    api->ReleaseSessionOptions(options);api->ReleaseEnv(env);
    return 0;
}
