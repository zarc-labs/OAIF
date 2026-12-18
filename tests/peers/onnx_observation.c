/* Original local review peer. Uses the pinned public ONNX Runtime C API header
 * supplied by the verification environment; never loads an external user model. */
#include <onnxruntime_c_api.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#include <string.h>

static const OrtApi *api;
static void check(OrtStatus *s) {
    if (s != NULL) {
        fprintf(stderr, "ORT: %s\n", api->GetErrorMessage(s));
        api->ReleaseStatus(s);
        exit(1);
    }
}
int main(int argc, char **argv) {
    if (argc != 3) return 2;
    const OrtApiBase *base = OrtGetApiBase();
    if (strncmp(base->GetVersionString(), "1.21.", 5) != 0) return 3;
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
