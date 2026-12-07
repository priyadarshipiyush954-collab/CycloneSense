# Geospatial audit

Audited revision: `987261d1860856e13392bf919a5f78375e1a00b1` (local `main`). Repository paths below are relative to the root at this revision.

The current application visualizes storm locations, observed fixes, experimental tracks, historical outcomes and approximate coastal proximity. It does not store customer sites or calculate asset-level physical hazard, disruption or loss.

| Operation | Implementation | Limit |
|---|---|---|
| Coordinates and display | GeoJSON uses longitude/latitude; Leaflet consumes latitude/longitude. GIBS serves EPSG:3857 tiles. `server/gdacs.ts`, `src/LiveMap.tsx`, `src/gibs.ts`. | Prediction requests enforce physical coordinate ranges. The active-event parser checks numeric type with weaker range validation. Validate finite values and ranges at ingestion, including missing values. |
| Region and units | GDACS centroids are classified by a North Indian Ocean bounding box. Severity with knot-like units is used directly; the other path divides by 1.852. `server/gdacs.ts`. | A rectangular region is a selection rule. Unknown source units should remain unknown. Preserve averaging interval alongside knots, and pressure in hPa. |
| Observed and forecast tracks | GDACS parser distinguishes observed fixes and provider cone. The UI reads observed fixes and overlays its computed forecast and error envelope. In replay, actual subsequent positions are separate. `server/gdacsTrack.ts:113–174`, `src/App.tsx:123–176`, `src/LiveMap.tsx:176–245`. | Retain observation time, provider issue time and geometry type end to end. A retrieval time or local time fallback does not prove the provider issued a fix then. |
| Coast and landfall | `app/trajectory.py:144–246,283` uses great-circle distance and a coastline vertex index. Coverage guards handle missing geographic regions, including the Americas. | Coast proximity and approximate intercept depend on geometry resolution and coverage. They do not give surge depth or site impact. |
| Forecast cone and confidence | Lead radii derive from historical error statistics, or baseline values. Legacy output extends the final motion vector to +72h and scales the radius. `app/trajectory.py:672–679,834–875,924–931`. | No calibrated coverage, damage probability or independently verified landfall timing accuracy. |
| Hazard and asset data | `public/coast.json` and `public/demo-storms.json` are bundled reference files. API export uses fixed example fixes (`app/main.py:168–171`). | No site registry, time-indexed hazard footprint or reproducible asset intersection identified. |

## Requirements for a first exposure query

Start with one tenant-owned Indian point asset and one authorized, versioned hazard footprint with a stated physical meaning. Record CRS, axis order, geometry validity, issue time, valid time, units and source revision. In PostgreSQL/PostGIS, index the geometries and retain the exact advisory and asset versions used by a query. Include a boundary case, an outside case, a stale footprint and an invalid-coordinate case as acceptance fixtures.

A distance to the forecast centre answers a proximity question. Physical exposure needs hazard intensity or extent at the asset; disruption additionally needs an operational threshold; financial loss requires vulnerability and value data. There is no evidentiary basis here for converting any of those into a calibrated probability. This is a design dependency, not a schema or application change.
