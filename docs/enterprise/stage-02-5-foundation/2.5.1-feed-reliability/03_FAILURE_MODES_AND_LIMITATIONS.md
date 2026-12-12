# Failure behavior and limits

The search returns a capped set of provider reports. Missing events, delayed publication, unavailable source time, paging and geographic limitations prevent declaring a cyclone-free region from this result. No new official feed, licence or scientific approval is implied. Individual observation ages may exceed retrieval age; the provisional retrieval deadline does not validate physical conditions.

The process holds one last accepted snapshot and one pending refresh. HTTP errors, timeouts, invalid JSON and schema failures do not replace the snapshot or advance lastSuccess. Error categories travel in the response rather than raw upstream messages. With no prior snapshot the count is unknown. With a fresh prior snapshot a failed attempt shows dated last-known data. With an expired snapshot the health is stale regardless of cache presence. A newly loaded page may have fewer records, including none; both the label and count remain qualified.

Cold starts, evictions and separate serverless instances can see different histories. The browser can keep a snapshot when a later request reaches an empty failed instance. Reloading the page loses that client fallback. Idle or suspended tabs may render late when resumed. No inter-instance lock, durable history, provider SLA, fleet-wide retry budget or operational availability guarantee is implemented.

The dashboard does not request a fresh experimental track for last-known selected reports. Historical replay is independently labelled. This change does not redesign or scientifically validate trajectory inference. No live provider outage was induced.

## Map legend design-hook exception

The top border of `.tj-legend i` in `src/styles.css` draws an 18-pixel track sample on a zero-height element. Its solid and dashed variants distinguish observed and forecast tracks. The Impeccable `border-accent-on-rounded` finding at line 256 classifies this as a card accent. The declaration predates Stage 2.5.1 and its rendering is intentional.

The workspace hook configuration outside this repository pairs that one rule with value `*` and the exact path to this checkout’s `src/styles.css`. The finding supplies no specific value. This is the narrowest configuration matcher documented by the installed hook. It also masks future matches of the same rule elsewhere in this stylesheet, so review new rounded cards here manually. Other rules and files retain their checks.

The engine also supports a narrower inline `impeccable-disable-next-line` comment. The installed hook guidance prefers configuration for files maintained in the repository. The existing file-scoped exception was retained. This PR adds no CSS change or shared hook setting.

**Rollback:** revert the implementation commit through normal review and rebuild both adapters and the client together. Clear old HTTP caches on a future controlled release if relevant. Reverting the full client would restore the known misleading badges; withhold the affected panels or keep the explicit unknown-count handling until a replacement is verified. No migrations or data repair are required.
