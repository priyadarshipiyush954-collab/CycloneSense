# Timestamp and unit rules

GDACS event start, modification and retrieval are separate. utcStamp normalizes offset dates and interprets zone-less provider timestamps under the UTC convention. Impossible calendar dates and missing event years stay unknown. Geometry uses todate as the partition. Modification time alone cannot establish a fix.

gdacs-retrieval-v1 retains the ten-minute cache and provisional default 30-minute maximum retrieval age. A failed refresh preserves accepted records under Stage 2.5.1 precedence. This measures software reuse only. Open-Meteo requests UTC model times. GIBS slots identify a requested layer. Tile arrival cannot establish acquisition time.

IBTrACS strings carry the UTC convention in scientificSource. The replay client normalizes fixes before submission. Python valid_time computes reference plus lead, withholding absolute dates for absent, invalid or unzoned references. Known times must increase. The browser rejects inconsistent supplied validity and lead differences. Generation has no official issue-time meaning.

providerWind keeps original units and unrounded kt. Divide km/h by 1.852 or multiply m/s by 3600/1852. windKt rounds to whole knots for compatibility. Unknown units and invalid quantities yield null. USA_WIND has the recorded one-minute target convention. GDACS averaging remains unknown. No averaging-period conversion occurs.

Pressure stays in hPa. Pa conversion is inapplicable. The pressure heuristic uses 6.7 × max(0, 1010 − hPa)^0.644 with the existing ceiling. Agreement thresholds are 10 and 25 kt. An image display floor applies only to an available raw prediction.

Coordinates use degrees, longitude first in GeoJSON and latitude first in Leaflet. Great-circle distance and radius scales use km. The legacy extension multiplies the 48 h radius by 1.45. No containment probability follows.
