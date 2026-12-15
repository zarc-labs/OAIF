#include "oaif/review_numeric.h"
#include "oaif/generated_envelope_metadata.h"
int main(void)
{
    int32_t value = 42;
    if (OAIF_REVIEW_ENVELOPE_VALUE_MAX != UINT32_C(1000000)) return 1;
    if (oaif_review_scale_i32(-1, 1, 2, &value) != OAIF_REVIEW_OK || value != -1) return 2;
    if (oaif_review_scale_i32(1, 1, 0, &value) != OAIF_REVIEW_INVALID || value != -1) return 3;
    return 0;
}
