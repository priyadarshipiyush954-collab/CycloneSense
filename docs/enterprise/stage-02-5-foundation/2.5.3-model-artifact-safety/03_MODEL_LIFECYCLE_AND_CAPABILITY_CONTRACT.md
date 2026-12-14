# Lifecycle and capabilities

FastAPI GET /capabilities reads process state without triggering a load. GET /health remains a liveness check. Express GET /api/capabilities forwards the configured Python snapshot with a five-second timeout and no-store. A failed proxy returns 503 CAPABILITIES_UNAVAILABLE. The separate Vercel function reports unsupported local wind, morphology and demonstration tasks and unknown trajectory state across process boundaries. The trajectory response identifies the runtime that actually ran.

Service status describes the responding process. Monitoring status is unknown here because feed health belongs to /api/active-cyclones. Each capability has id, state, available, reasonCode, verification, version and eligibility. FastAPI adds method, loaded, presence, compatibility and verified digest where known. A null means unavailable evidence or an inapplicable field. Unknown never authorizes submission.

```mermaid
stateDiagram-v2
    [*] --> unknown
    unknown --> loading : first forecast
    unknown --> missing : wind absent
    unknown --> unverified : wind lacks pin
    unknown --> disabled : policy
    loading --> ready : verified and initialized
    loading --> missing
    loading --> verification_failed
    loading --> incompatible
    loading --> unsupported_runtime
    loading --> failed
```

TrajectoryEngine holds a lock through verification and construction. Waiting callers reuse the terminal result. No automatic retry or rehash occurs. Restart the process after reviewed changes. Initialization failure withholds the learned capability. Per-request inference errors withhold that result. The existing model remains initialized after a request-level error.

Reason codes include ARTIFACT_MISSING, ARTIFACT_UNVERIFIED, ARTIFACT_INTEGRITY_FAILED, ARTIFACT_FORMAT_UNSUPPORTED, ARTIFACT_INCOMPATIBLE, MODEL_DISABLED, MODEL_LOADING, MODEL_LOAD_FAILED and RUNTIME_UNSUPPORTED. Input failures retain 400, 413, 415 or 422. Unavailable inference uses 503 with a safe detail and code.
