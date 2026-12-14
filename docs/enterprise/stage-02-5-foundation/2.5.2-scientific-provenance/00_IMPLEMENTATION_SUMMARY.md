# Scientific provenance and data labeling

Base 904a01acb20ece1ef336c5ef37d1c4a07d4d0f57 includes the feed implementation and verification in #51 and #52. Previously the dashboard could treat an unknown severity unit as km/h, the geometry parser used host time to classify undated positions, image rules returned apparent physical measurements, and arbitrary storm IDs could label fixed example tracks.

## Implementation boundaries

Express and Vercel use the same GDACS adapters. shared/cycloneFeed.ts retains nullable counts, last-known records and all five health states. shared/provenance.ts records method separately from source. app/provenance.py and app/schemas.py carry metadata through FastAPI and the standalone trajectory engine. No advisory connection was added.

The React cards, map legend, timeline, lab and replay distinguish retrieval, historical fixes, model output and heuristic values. Cancelled requests cannot publish a successful trajectory after selection changes. The historical JSON adds metadata without replacing fixes. The example routes accept only demo. The map legend stylesheet and Impeccable scope are unchanged.

See [field inventory](01_SCIENTIFIC_FIELD_INVENTORY.md), [wire contract](02_PROVENANCE_CONTRACT.md), [time and units](03_SOURCE_TIMESTAMP_AND_UNIT_RULES.md) and [verification](04_TEST_MATRIX_AND_RESULTS.md).
