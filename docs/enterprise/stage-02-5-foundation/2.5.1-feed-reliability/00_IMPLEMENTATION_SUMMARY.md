# Stage 2.5.1 implementation

Base: `23802d9fbf713886ddef0fea17362c98d137f811`, the Stage 2 merge. Scope: GDACS secondary cyclone-event awareness in the existing dashboard.

## Reproduction on the unchanged base

A Node fixture read the actual `const all = ...` expression from `src/App.tsx`, evaluated it against `{ok:false,cyclones:[]}`, and evaluated the alert badge and storm-strength conditions. Its output was `offline upstream failure: false alert badge: 0 active strength empty: true`. No live service was required. The server represented a cold failure using an empty array; the UI counted the array for the badge, regional/worldwide gauges, alert colours and strength empty state even while another panel reported the outage.

## Route and UI changes

Both Express (`server.ts`) and Vercel (`api/active-cyclones.ts`) call the same adapter and serve a readable HTTP 200 health body with no-store. Their old HTTP cache policies differed. The event adapter stages validated results before updating its process-local snapshot and coalesces concurrent refreshes. Per-event geometry is a separate GDACS route; the dashboard now avoids using failed or stale geometry as a fresh trajectory input.

The React client validates responses, keeps last-known data across transport failures, ages the snapshot locally, polls every ten minutes and cancels on unmount. A bounded fetch replaces unchecked JSON. The summary, alerts, selected details, markers, gauges, search records, trajectory empty state and strength chart now distinguish reported/last-known events from confirmed counts. Unknown numeric gauge values omit the coloured arc. The independent UTC clock is labelled as a clock. Historical hindcast remains available.

See [wire contract](01_FEED_HEALTH_CONTRACT.md), [verification](02_TEST_MATRIX_AND_RESULTS.md) and [rollback](03_FAILURE_MODES_AND_LIMITATIONS.md).
