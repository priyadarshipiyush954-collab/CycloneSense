# Browser matrix

Windows Edge 159.0.4402.55 via playwright-core 1.66.0. CHROMIUM_BIN selects an installed browser. Each test uses a fresh context, reduced motion, loopback origin and blocked external requests. Touch is emulated through 768 pixels. Font readiness and app state precede measurement. Failures propagate with scenario, viewport or assertion details. The existing CLI smoke runner uses a separate temporary profile.

| CSS pixels | Fixture | Checks |
|---|---|---|
| 1440 × 900 | healthy | Reported storm, search, experimental waypoints, expanded layers |
| 390 × 844 | unavailable | Current count unknown and no active zero |
| 320 × 568 | replay | Retrospective source, keyboard selection and scrollable comparison |
| 768 × 1024 | missing | File selection, rejection, pressure field and blocked submission |
| 1024 × 768 | partial | Partial coverage, playback speed and keyboard movement |
| 320 × 568 | long-name | Long unbroken storm name and page containment |

Page width now equals viewport width at all six cases. The former 355 px replay width came from fixed grid minima and table sizing. Scientific tables and horizontal navigation can scroll internally. Layer and storm rectangles are compared when both appear. The legend and zoom checks guard control overlap. The map's clipped geography and tile labels still depend on pan and zoom. Full storm details remain in the separate list.

The original 15 CLI scenarios remain distinct from the six component and keyboard cases. Docker adds one real capability check to the 15. The remaining network responses are fixtures. No Safari, Firefox, physical-device touch, screen reader or OS zoom claim. Narrow CSS widths exercise reflow only.
