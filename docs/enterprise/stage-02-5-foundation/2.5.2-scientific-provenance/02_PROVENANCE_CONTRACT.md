# Wire contract

shared/provenance.ts defines the Node and browser vocabulary. app/provenance.py produces Python metadata and app/schemas.py validates the response classes. The standalone handler uses the same engine. Common keys are sourceClass, provider, product, method, limitations, validationStatus and operationalEligibility. Producers set unverified and not_approved. Unknown or inapplicable metadata is null or absent.

| Source class | Evidence and behavior |
|---|---|
| official_advisory | Issuer, product and source reference required by constructors. Synthetic tests only. |
| provider_reported | Named service and product. GDACS is secondary. Open-Meteo supplies model values. |
| observation | Reserved for attributable measurement. Retrieval alone is insufficient. |
| historical_best_track | Retrospective dataset, storm ID and analysis fixes. |
| experimental_prediction | Actual learned path, generation time, model identity where available. |
| heuristic_estimate | Rule, motion or pressure method with explicit limits. |
| synthetic_example | Fixed inputs or illustrative template. |
| unavailable / unknown | Failed service or insufficient evidence. No confirmed count inferred. |

## Field references and compatibility

Feed scope, policy, currentCount, lastKnown, reason and retrieval deadline stay on the envelope. Each GDACS event carries provenance and windSource. Geometry observed null belongs to neither subset. asOf can be null. Inputs tagged gdacs, ibtracs or unknown remain caller declarations. Trajectory metadata records intensityOrigin, inputTimes, qualityFlags, referenceTime, artifact basename and modelVersion. Waypoints add validAt. Legacy +72 h overrides the parent class.

Pattern confidence and probabilities are normalized heuristic scores. grad_cam_grid is relative contrast and grad_cam_saliency_hash identifies the uploaded bytes. Physical proxy fields are nullable. Wind multi_metric has independent heuristic metadata. The unavailable registry exposes currentCount null. Vercel wind still returns 503. GeoJSON keeps metadata in feature properties. Non-demo export IDs receive 422. Replay scientificSource is independent of the existing training split field.
