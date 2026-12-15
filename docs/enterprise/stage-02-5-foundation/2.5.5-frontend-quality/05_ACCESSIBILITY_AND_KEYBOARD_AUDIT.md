# Accessibility audit

Engineering reference checked for this stage: [WCAG 2.2](https://www.w3.org/TR/WCAG22/), especially 1.4.3, 1.4.10, 2.1.1, 2.1.2, 2.4.7, 2.4.11, 3.3.2, 4.1.2 and 4.1.3. axe-core 4.14.1 runs on the full document with wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa and best-practice. No hidden map exclusions. Initial results count repeated elements across states.

| Rule | Impact | Affected nodes across first five scans | Correction |
|---|---|---:|---|
| aria-command-name | serious | 3 | Label each Leaflet marker using the same text as the tooltip |
| color-contrast | serious | 47 | Adjust secondary text, blue actions, status and replay colors |
| label-content-name-mismatch | serious | 10 | Keep the visible storm, year and unseen badge in the name with additional provenance text |
| landmark-one-main | moderate | 5 | Native main element |
| region | moderate | 116 | Enclose dashboard body in main |
| heading-order | moderate | 1 | Replay heading follows its card level |
| scrollable-region-focusable | serious | 1 | Named keyboard-scrollable table wrappers |

A later rerun also caught a white city label on a light map area and a Leaflet attribution link distinguished only by color. City and waypoint text now have dark backplates and attribution links are underlined. Six final automated pages returned zero violations. axe incomplete results for color contrast and visible label matching still require human judgment. The intentionally unnamed button failed the negative control. Screen-reader announcements, live tile contrast, real touch targets and comprehensive geographic navigation require manual review. This is no WCAG certification.

Keyboard checks use Tab, Shift+Tab, Enter, Space, Escape and arrows. They exercise skip link, navigation, map entry and exit, zoom control presence, radio selection, details closure and focus return, playback, city select, upload-label outline and replay table access. Focus is placed directly for some individual control checks. No positive tab indices. The map retains native Leaflet keys and a separate reported storm list.

Manual screenshot review at 320 and 1440 showed overlapping imagery feedback and layer controls. Moving the banner into flow and reserving overlay space addressed the collision. The legend retains solid observed, dashed forecast, later best-track and shaded cone samples. The existing user-level Impeccable border-accent-on-rounded exception is file-scoped to src/styles.css, motivated by .tj-legend i. It was neither edited nor added to CI.
