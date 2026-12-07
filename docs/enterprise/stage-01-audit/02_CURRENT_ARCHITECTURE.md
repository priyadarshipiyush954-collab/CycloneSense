# Current architecture

Audited revision: `987261d1860856e13392bf919a5f78375e1a00b1` (local `main`). Repository paths below are relative to the root at this revision.

The lockfile resolves React 19.2.8, Leaflet 1.9.4, Vite 6.4.3 and Express 4.22.2. The full API specifies FastAPI >=0.110.0; the audit host had 0.143.2. The application API version string 1.3.0 is independent of the installed framework version. Evidence: `package-lock.json`, `requirements-ml.txt`, `app/main.py:62–67`.

```mermaid
flowchart TD
    UI["React dashboard / Leaflet"]
    UI -->|tiles| G["NASA GIBS"]
    UI -->|city forecast| W["Open-Meteo"]
    UI -->|replay and coastline| J["public JSON files"]
    UI -->|events and tracks| N["Express routes or Vercel TS handlers"]
    N --> D["GDACS"]
    UI --> P["Express prediction proxies"]
    P --> F["FastAPI"]
    UI -->|configured API URL| F
    UI --> V["Vercel Python trajectory function"]
    V --> E["Shared trajectory engine"]
    F --> E
    E --> R["NumPy GRU, local torch fallback, or extrapolation"]
    F --> A["Wind model if external checkpoint supplied"]
    F --> H["Pattern heuristic and example exports"]
    UI --> S["Vercel wind function: 503"]
```

**Implemented in source:** imagery, storm and track parsing, caching, dashboard requests, hindcast scoring, schema validation and trajectory runtime selection. **Partial:** wind integration has a contract and loader but lacks the checkpoint in this repo. **Experimental:** learned predictions, motion fallback, coastal intercept and pattern heuristics. **Missing:** issued-advisory archive, tenant persistence, asset exposure, authenticated enterprise API and alert delivery. See [endpoint inventory](04_BACKEND_API_AUDIT.md).

GDACS returns source, fetch time and stale/error flags. Caches live in individual processes. GIBS and Open-Meteo requests originate in the browser. The historical replay uses local JSON. No application database or durable record of a forecast as issued was identified. Sources: `server/gdacs.ts`, `server/gdacsTrack.ts`, `src/gibs.ts`, `src/weather.ts`, `public/`.

The serving profiles share the trajectory engine but duplicate transport validation. For example, the Vercel function caps the number of observations while the full API schema only sets a minimum. The wind proxy and direct Python URL can produce different availability from the Vercel route. A single `App.tsx` coordinates polling, selection, replay and visualization. Process-local state, multiple deployment manifests and historical UI code increase the number of paths to verify per release. Sources: `app/schemas.py:78–84`, `api/predict/trajectory.py:28–48`, `src/WindEstimator.tsx:33–36`, `frontend/src/main.jsx:143`.
