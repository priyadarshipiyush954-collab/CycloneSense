# Frontend information architecture

Preserve React, TypeScript, Vite and Leaflet. `src/App.tsx` currently coordinates feed polling, selection, weather, replay and prediction requests. `src/LiveMap.tsx` and `src/WindEstimator.tsx` provide separable views. Stage 2 describes navigation and data semantics only. Stage 2.5 gates precede Stage 3 visual work.

| Destination | Main user decision | Required evidence or action |
|---|---|---|
| Overview / Live monitor | Does a fresh advisory require review? | Show issuer, valid time, coverage and source state on both map and counts. Distinguish satellite acquisition, observation and forecast times. |
| Asset portfolio / detail | Which sites are close to an issued track? | Scope all lists to org. Show site version, closest distance/time, source revision and coverage; allow authorized revisions. |
| Historical replay | What was known at the selected time? | Separate as-known and retrospective modes. Label corrections, later best tracks and events unavailable at the cutoff. |
| Risk intelligence | Which physical measurements exist at the site? | Separate distance, physical exposure, vulnerability and loss. Disable unsupported levels and explain missing evidence. |
| Alerts / reports | What caused this notification or conclusion? | Link to frozen assessment and source revision. Distinguish delivered, acknowledged, corrected and withdrawn. |
| Research laboratory | Which experimental method is available for these inputs? | Show task/version, domain, assumptions, imputation and reason for withholding. No lab output in official advisory series. |
| Source health / organization settings | Is the source current, and who can access the portfolio? | Display attempt, success, validity and outage reason; restrict keys, membership and settings to admins. |

**State contract.** Loading uses a pending state; confirmed empty requires a fresh complete snapshot with absence semantics. Partial records remain visibly incomplete. Stale records carry last-known values and an absolute timestamp. Unavailable/unknown returns no current count. A client request error allows retry and retains separately labelled last-known data if permitted. Never derive a count from a missing array. Show units, source class and timestamps with text as well as colour; maintain distinctions in tables, chart labels and exported reports.

Acceptance: use the same offline scenarios across dashboard, map, gauges and report preview. Check keyboard-only workflows, screen-reader names and announcements, focus after errors, reduced motion, narrow screens and map alternatives. Stage 1 inspected CSS and source, not actual browser behavior. Performance testing should measure tile canvas processing and playback on a representative mobile device before promising responsiveness.
