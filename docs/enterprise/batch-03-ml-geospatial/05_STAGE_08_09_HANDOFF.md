# Handoff and recovery

Keep the branch in draft pending review. No production migration was run. To abandon the change, stop the isolated stack and retain its data until disposal is approved. For a future approved upgrade, first snapshot the database and source store and rehearse restore. Migrations 003 and 004 are forward-only. If recovery is needed, stop writes, preserve new audit records, restore a matching pre-upgrade database and source store in isolation, reconcile writes, then pair revision 002 with the previous application. Verify readiness and tenant boundaries before any cutover. A code-only rollback against 004 fails the old readiness check.

Stage 8 planning should confirm the pilot, roles, identity provider, retention, authorization for the selected sources, operational ownership and limits under realistic load. Review accessible map alternatives, screen readers and keyboard navigation. Keep customer imports, alerts and live provider claims gated.

Stage 9 planning should require scientific ownership, independent storm and later-period evaluations, documented training rights, artifact custody, calibration and approved hazard products with coverage, vertical datum and no-data controls. Validate vulnerability and economic assumptions independently. Model A remains blocked. No subsequent implementation is included.
