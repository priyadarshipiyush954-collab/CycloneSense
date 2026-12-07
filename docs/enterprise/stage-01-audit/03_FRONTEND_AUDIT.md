# Frontend audit

Audited revision: `987261d1860856e13392bf919a5f78375e1a00b1` (local `main`). Repository paths below are relative to the root at this revision.

The current app mounts from `index.html:17` through `src/main.jsx`. It uses anchor navigation, React hooks and component-local state. `App.tsx` owns feed, selected storm, trajectory, replay, weather and playback state; `LiveMap`, `WindEstimator` and panel components handle narrower interactions. The legacy frontend's package forwards to the root and its separate JSX code calls an unregistered detection endpoint.

| Display | Source and transformation | Interpretation or defect |
|---|---|---|
| Storm list, location, strength and counts | `server/gdacs.ts` parses GDACS events. `src/App.tsx:104–110` polls. Counts use the event array; near-India uses a bounding box. | An upstream error returns an empty array with a failure flag. Secondary gauges and strength comparisons can turn loading or failure into apparent zero activity. |
| Weather and 48-hour pressure chart | `src/weather.ts:20–49` parses Open-Meteo current and hourly values at a selected city. UI identifies the time and source at `src/App.tsx:350`. | City modelled surface pressure is distinct from the cyclone's central pressure. |
| Satellite playback | `src/gibs.ts:13–54`, `src/LiveMap.tsx`. NOAA-20 VIIRS daily true colour, Terra MODIS IR and Himawari IR with time-slot probes. | Time labels and tile success reflect requested slots. Availability and age of a particular scene need separate provenance. |
| Track forecast | `src/App.tsx:145–176`, `src/trajectory.ts`. Takes GDACS observed fixes and supplies current wind on the last fix when known. | Missing geometry falls back to a centre fix. The screen shows imputation and model disclaimers; not every panel retains source freshness. |
| Historical replay | `public/demo-storms.json`, `src/App.tsx:123–143`. Scores forecast waypoints against subsequent recorded fixes. | Case-specific hindcast, with observed and predicted lines drawn separately. Demo outcomes are known. |
| Image-derived wind | `src/WindEstimator.tsx:33–95`. Multipart image, optional pressure, loading and error states. | Real request; default Vercel handler always returns 503. A separate Python runtime and checkpoint are necessary for an estimate. |
| Official warnings | `src/App.tsx:256,512–517`. IMD links and research notice. | A link does not ingest an advisory or establish official forecast status. |

## Usability and performance evidence

The UI includes a skip link, accessible names for playback controls, table headings, focus styles, responsive breakpoints and reduced-motion CSS (`src/App.tsx:235,451–490`, `src/styles.css:10,169–185`). Physical keyboard navigation, screen readers, mobile map sizing, contrast and frame rate were not browser-tested. The map offers a geographic view but no saved asset, portfolio, client role or report workflow.

Leaflet is updated imperatively. True-colour tile processing reads canvas pixels and inspects neighbouring pixels, and playback loads tiles as the frame changes (`src/LiveMap.tsx:19–42`). These are plausible slow paths on mobile; no latency or memory measurement was collected. Preserve the source and stale-state distinctions before using the dashboard for unattended monitoring.
