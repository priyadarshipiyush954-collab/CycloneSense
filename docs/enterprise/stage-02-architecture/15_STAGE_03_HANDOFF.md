# Handoff to the foundation review and Stage 3

**Next eligible development stage: Stage 2.5 Foundation Stabilization.** Stage 3 is downstream of the 2.5.7 acceptance review. Documentation approval alone authorizes no implementation or production change.

The incoming team should start from the [implementation roadmap](14_IMPLEMENTATION_ROADMAP.md) and [decision register](13_ARCHITECTURE_DECISION_RECORDS.md). Use small offline fixtures and preserve the research tree. The expected first demonstration is an India-scoped monitor that correctly displays fresh, stale, partial and unavailable data, including when the model can run but the official feed is unavailable.

## Evidence to hand forward

1. A commit-specific contract and UI matrix showing every feed state, product scope, timestamp and source of truth. Confirm that no panel renders a feed failure as zero.
2. A model capability inventory and safe failure results. Keep Model A unavailable until D06 is closed and the scientific release criteria are met. Archived prediction arithmetic is historical evidence, not an inference reproduction.
3. A locked runtime, SHA/digest, real lint/type/build outputs, offline Python/TS results and browser smoke results. The Stage 1 ledger recorded five Python tests, with broader execution blocked. Never carry those outcomes forward as tests of a new release.
4. A rollback rehearsal, reference fixtures, outstanding risks and owner approval for each exposed feature. Verify deployed behavior separately if later authorized.
5. A tenant and data-access gate before any private pilot data: membership enforcement, isolation across jobs and exports, licensed source use and time-aligned evidence.

## Decisions still requiring owners

Pilot operator unconfirmed; Paradip Port is only a candidate site. IMD/RSMC New Delhi is a candidate provider subject to authorized access and verified commercial rights. Both scientific ownership and operating domain remain open. Model A and dataset custody remain unconfirmed. Monthly availability of 99.5%, four-hour recovery and one-hour recovery point are provisional planning targets. Retention awaits customer, rights and legal review. No partnership, performance commitment or permission follows from this handoff.

**Exit decision.** Proceed to Stage 3 only with documented passage of 2.5.1–2.5.7 and a separately approved implementation scope. Missing rights may permit an offline synthetic demonstration while blocking commercial data use. Missing scientific approval withholds the associated forecast or hazard feature. Start the eventual enterprise rollout with one authorized operator, one versioned asset and one attributable advisory, then add validated physical exposure when suitable data exists.
