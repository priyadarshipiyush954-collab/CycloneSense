# Failure and fallback behavior

```mermaid
sequenceDiagram
    participant UI as Dashboard
    participant API as Research API
    participant V as Artifact verifier
    UI->>API: Read capabilities
    API-->>UI: Current process state
    UI->>API: Submit trajectory fixes
    API->>V: Verify pinned selection on first use
    alt Verified and compatible
        V-->>API: Verified byte snapshot
        API->>API: Restricted decode and output checks
        API-->>UI: Experimental prediction with runtime and digest
    else Missing or rejected
        V-->>API: Safe reason code
        API-->>UI: Heuristic path with fallbackReason
    end
    UI->>API: Direct wind request when unavailable
    API-->>UI: 503 and unavailable provenance
```

The wind action requires an explicitly available verified ready response. An offline capability service leaves it disabled. The synthetic browser fixture requires an explicit fixture method and matching synthetic result. There is no production fixture selector. Upload reads are bounded at 10 MiB plus one byte, with MIME, readable-image, pixel and aspect checks before resizing. Pressure alone cannot create a successful response.

Motion remains a separate heuristic. Missing NPZ permits the pinned PT candidate. A rejected present candidate ends learned initialization. Forecast provenance includes fallbackReason, artifactSha256, actual method, quality flags and separate reference and generation times. Invalid learned output returns INVALID_MODEL_OUTPUT. Other execution failures use INFERENCE_FAILED. Neither condition invokes a synthetic substitute.

The map and replay keep the existing legend and last-known rules. Radii remain uncalibrated. Official availability stays independent. The archived 16.424 kt MAE describes arithmetic on 334 historical predictions across 15 storms. This stage reports no new wind accuracy.
