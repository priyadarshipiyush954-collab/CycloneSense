# Batch 3 engineering evidence

Base f6d900fcf9c3349c07221ea7b3102f804cd49e7b includes [Batch 2](https://github.com/priyadarshipiyush954-collab/CycloneSense/pull/58). [Draft 64](https://github.com/priyadarshipiyush954-collab/CycloneSense/pull/64) targets main. The exact feature branch is excluded from Vercel deployment. CI uses ephemeral services. No publication, production migration or merge.

Migration 003 adds model_versions, model_evaluations and model_predictions. Migration 004 adds risk_assessments with JSON evidence and a partial geography index on assets. Signed identity, selected membership and transaction-local context scope private queries. Only owners and analysts may append. Composite foreign keys bind org, asset version and prediction storm. Inserts carry actor and request IDs. The API has no update or delete grants on either evidence table.

| /api/v1 routes | Access |
|---|---|
| GET /models, /models/{id}, /models/{id}/evaluations | Public registry metadata |
| POST /predictions/trajectory, GET /predictions, /predictions/{id} | Tenant retrospective predictions |
| POST /assessments, GET /assessments, /assessments/{id}, /assets/{id}/assessments | Tenant proximity and history |
| GET /storms/{id}/nearby-assets, /hazard-layers | Tenant filter and empty capability |

Forecast Lab and Research show model identities and matched metrics alongside runtime status. Coastal Assets selects saved records, storms, current or retrospective sources and radius. History includes source, timestamp, sample or segment and filter outcome. Map controls cover the track and filter. Synthetic demo mode remains separate.

Read the [registry](01_MODEL_REGISTRY_AND_ML_LIFECYCLE.md), [evaluation](02_DATASET_AND_EVALUATION_EVIDENCE.md), [screening method](03_GEOSPATIAL_ASSESSMENT_ENGINE.md), [verification](04_TEST_RESULTS_AND_SCIENTIFIC_LIMITATIONS.md) and [rollback and handoff](05_STAGE_08_09_HANDOFF.md).
