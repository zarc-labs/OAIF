/* Original limited FMI 3 Co-Simulation C ABI fixture, not a complete FMU.
 * Source value set only by the local harness, never by FMI client actuation. */
#include <fmi3Functions.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

/* NATC-03: report the observed FMI 3 basic-type widths so the Python
 * ctypes mirrors can assert them instead of trusting implicit defaults.
 * out[0]=sizeof(fmi3Boolean) out[1]=sizeof(fmi3Float64)
 * out[2]=sizeof(fmi3Status) out[3]=sizeof(fmi3ValueReference)
 * out[4]=sizeof(fmi3Instance) */
void oaif_fmi3_layout(size_t out[5]) {
    out[0]=sizeof(fmi3Boolean);
    out[1]=sizeof(fmi3Float64);
    out[2]=sizeof(fmi3Status);
    out[3]=sizeof(fmi3ValueReference);
    out[4]=sizeof(fmi3Instance);
}

struct instance { unsigned state; uint32_t count; double time; };
static uint32_t fixture_source;
void oaif_fixture_source(uint32_t value) {fixture_source=value;}
const char* fmi3GetVersion(void) {return "3.0";}
fmi3Instance fmi3InstantiateCoSimulation(
    fmi3String instanceName, fmi3String instantiationToken, fmi3String resourcePath,
    fmi3Boolean visible, fmi3Boolean loggingOn, fmi3Boolean eventModeUsed,
    fmi3Boolean earlyReturnAllowed,const fmi3ValueReference requiredIntermediateVariables[],
    size_t nRequiredIntermediateVariables, fmi3InstanceEnvironment instanceEnvironment,
    fmi3LogMessageCallback logMessage, fmi3IntermediateUpdateCallback intermediateUpdate) {
    (void)resourcePath;(void)visible;(void)loggingOn;(void)requiredIntermediateVariables;
    (void)instanceEnvironment;(void)logMessage;(void)intermediateUpdate;
    if (!instanceName || !instantiationToken || strcmp(instantiationToken,"oaif-synthetic-review-token")
        || eventModeUsed || earlyReturnAllowed || nRequiredIntermediateVariables) return NULL;
    struct instance *p=calloc(1,sizeof(*p));
    if (p) p->count=fixture_source;
    return p;
}
void fmi3FreeInstance(fmi3Instance instance) {free(instance);}
fmi3Status fmi3EnterInitializationMode(fmi3Instance instance, fmi3Boolean toleranceDefined,
    fmi3Float64 tolerance, fmi3Float64 startTime, fmi3Boolean stopTimeDefined, fmi3Float64 stopTime) {
    (void)toleranceDefined;(void)tolerance;(void)stopTimeDefined;(void)stopTime;
    struct instance *p=instance;
    if (!p || p->state!=0 || !isfinite(startTime)) return fmi3Error;
    p->state=1;p->time=startTime;return fmi3OK;
}
fmi3Status fmi3ExitInitializationMode(fmi3Instance instance) {
    struct instance *p=instance;
    if (!p || p->state!=1) return fmi3Error;
    p->state=2;return fmi3OK;
}
fmi3Status fmi3GetUInt32(fmi3Instance instance,const fmi3ValueReference refs[], size_t nrefs,
    fmi3UInt32 values[],size_t nvalues) {
    struct instance *p=instance;
    if (!p || p->state!=2 || nrefs!=1 || nvalues!=1 || !refs || !values || refs[0]!=1) return fmi3Error;
    values[0]=p->count;return fmi3OK;
}
fmi3Status fmi3DoStep(fmi3Instance instance, fmi3Float64 currentCommunicationPoint,
    fmi3Float64 communicationStepSize, fmi3Boolean noSetFMUStatePriorToCurrentPoint,
    fmi3Boolean *eventHandlingNeeded, fmi3Boolean *terminateSimulation,
    fmi3Boolean *earlyReturn, fmi3Float64 *lastSuccessfulTime) {
    (void)noSetFMUStatePriorToCurrentPoint;
    struct instance *p=instance;
    if (!p || p->state!=2 || currentCommunicationPoint!=p->time
        || !isfinite(communicationStepSize) || communicationStepSize<=0
        || !isfinite(p->time+communicationStepSize) || !eventHandlingNeeded
        || !terminateSimulation || !earlyReturn || !lastSuccessfulTime) return fmi3Error;
    p->time+=communicationStepSize;*eventHandlingNeeded=false;
    *terminateSimulation=false;*earlyReturn=false;*lastSuccessfulTime=p->time;return fmi3OK;
}
fmi3Status fmi3Terminate(fmi3Instance instance) {
    struct instance *p=instance;
    if (!p || p->state!=2) return fmi3Error;
    p->state=3;return fmi3OK;
}
