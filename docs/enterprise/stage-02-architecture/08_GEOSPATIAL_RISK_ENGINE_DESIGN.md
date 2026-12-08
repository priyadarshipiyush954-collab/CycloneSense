# Geospatial risk engine

Existing `app/trajectory.py:144–246` provides distances and a partial coastline index; `src/LiveMap.tsx` draws observed and predicted paths. Neither is a site hazard model. The MVP starts with one tenant-owned fixed point and one selected evidence revision.

| Level | Method and units | Limits, validation and failure |
|---|---|---|
| 1. Proximity | WGS84 point-to-fix or minimum geodesic distance to a time-bounded observed/forecast segment, using PostGIS geography. Store km, closest segment, time or time bracket, asset revision and source class. | Interpolated motion is an assumption. Declare maximum allowed gap. Test lon/lat swaps, dateline crossings, endpoints, zero distance and geodesic reference pairs. Missing track → unknown. |
| 2. Physical exposure | Intersect hazard polygon or sample a validated grid at the asset; store physical quantity, unit, validity, statistic, native resolution, datum, resampling method and source revision. | Region-wide guidance cannot yield berth flood depth. Test boundaries, nodata, reference measurements and time mismatch. Missing coverage → unknown; never coerce nodata to zero. |
| 3. Vulnerability | Apply an approved versioned response curve for a compatible asset class and hazard intensity. | Requires site attributes and independent outcomes. Propagate uncertainty and withhold output outside the calibration domain. Future work. |
| 4. Disruption/loss | Combine validated vulnerability, operational thresholds, asset value and event scenario. Record downtime and monetary estimates separately. | Requires outcome data, independent validation and customer acceptance. No arbitrary damage probabilities or current quantitative loss product. Future work. |

**Coordinates and provenance.** Accept GeoJSON longitude then latitude; convert explicitly for Leaflet display. Validate finite values, bounds and SRID. A projected tile in EPSG:3857 is a display layer. Store exact track/layer revision, asset version, method version, issue time, valid interval and calculation time. Distinguish issuer wind averaging periods and vertical datums; withhold comparisons without supported conversions.

Example acceptance fixture: a site located at an issued track waypoint has zero proximity distance. With no matching hazard layer the same site has unknown physical exposure. If a corrected track moves the waypoint, a new assessment can supersede the earlier one without altering a previously generated report. Real site validation depends on an authorized operator, suitable source product and scientific owner.
