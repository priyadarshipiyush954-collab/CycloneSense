"""Screening alerts, bounded report storage and an explicitly assigned worker."""
from alembic import op

revision = "006"
down_revision = "005"


def upgrade():
    q = op.execute
    q("CREATE ROLE cyclone_worker LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS")
    q("ALTER TABLE risk_assessments ADD UNIQUE(org_id,id)")
    q("""CREATE TABLE worker_assignments(org_id uuid PRIMARY KEY REFERENCES organizations,
        actor uuid NOT NULL REFERENCES users)""")
    q("ALTER TABLE worker_assignments ENABLE ROW LEVEL SECURITY")
    q("ALTER TABLE worker_assignments FORCE ROW LEVEL SECURITY")
    q("CREATE POLICY assigned ON worker_assignments FOR SELECT TO cyclone_worker USING(true)")
    q("GRANT SELECT ON worker_assignments,data_sources,feed_health,ingestion_runs,profiles TO cyclone_worker")
    assigned = """org_id=nullif(current_setting('app.org',true),'')::uuid
      AND org_id IN (SELECT org_id FROM worker_assignments)"""
    for table, columns in {
        "channels":"""kind text NOT NULL CHECK(kind IN ('inbox','email-test','webhook-test')),
            enabled boolean NOT NULL, UNIQUE(org_id,kind)""",
        "alert_rules":"""actor uuid NOT NULL REFERENCES users, name text NOT NULL, asset uuid NOT NULL,
            storm uuid NOT NULL REFERENCES storms, kind text NOT NULL, threshold double precision NOT NULL,
            cooldown int NOT NULL, frequency int NOT NULL, channel text NOT NULL, enabled boolean NOT NULL,
            version int NOT NULL DEFAULT 1, updated_at timestamptz DEFAULT now(), checked timestamptz,
            FOREIGN KEY(org_id,asset) REFERENCES assets(org_id,id)""",
        "alerts":"""rule uuid NOT NULL, version int NOT NULL, assessment uuid NOT NULL,
            fingerprint text NOT NULL, evidence jsonb NOT NULL, status text DEFAULT 'open',
            UNIQUE(org_id,rule,version,fingerprint), FOREIGN KEY(org_id,rule) REFERENCES alert_rules(org_id,id),
            FOREIGN KEY(org_id,assessment) REFERENCES risk_assessments(org_id,id)""",
        "outbox":"""alert uuid NOT NULL, channel text NOT NULL, status text DEFAULT 'pending',
            attempts int DEFAULT 0, due timestamptz DEFAULT now(), failure text, UNIQUE(org_id,alert,channel),
            FOREIGN KEY(org_id,alert) REFERENCES alerts(org_id,id)""",
        "attempts":"""delivery uuid NOT NULL, outcome text NOT NULL, ordinal int NOT NULL,
            FOREIGN KEY(org_id,delivery) REFERENCES outbox(org_id,id), UNIQUE(org_id,delivery,ordinal)""",
        "jobs":"""status text NOT NULL, started timestamptz NOT NULL, completed timestamptz, next_run timestamptz,
            attempts int NOT NULL, failure text, detail jsonb, slot bigint NOT NULL, UNIQUE(org_id,slot)""",
        "reports":"""actor uuid NOT NULL REFERENCES users, kind text NOT NULL, format text NOT NULL,
            assessment uuid, storm uuid REFERENCES storms, checksum text NOT NULL,
            content bytea NOT NULL CHECK(octet_length(content)<=2000000),
            FOREIGN KEY(org_id,assessment) REFERENCES risk_assessments(org_id,id)"""
    }.items():
        q(f"""CREATE TABLE {table}(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          org_id uuid NOT NULL REFERENCES organizations, created_at timestamptz DEFAULT now() NOT NULL,
          UNIQUE(org_id,id),{columns})""")
        q(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        q(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        q(f"CREATE INDEX {table}_recent ON {table}(org_id,created_at)")
        guard = "org_id=nullif(current_setting('app.org',true),'')::uuid AND org_id IN (SELECT org_id FROM organization_memberships)"
        q(f"CREATE POLICY visible ON {table} FOR SELECT TO cyclone_api USING ({guard})")
        q(f"GRANT SELECT ON {table} TO cyclone_api")
        if table=="jobs":
            continue
        roles = "role='owner'" if table=="channels" else "role IN ('owner','analyst')"
        write = guard+f" AND org_id IN (SELECT org_id FROM organization_memberships WHERE {roles})"
        q(f"CREATE POLICY add_row ON {table} FOR INSERT TO cyclone_api WITH CHECK ({write})")
        q(f"GRANT INSERT ON {table} TO cyclone_api")
        if table not in ("attempts","reports"):
            q(f"CREATE POLICY edit_row ON {table} FOR UPDATE TO cyclone_api USING ({write})")
            columns = "(status)" if table=="alerts" else ""
            q(f"GRANT UPDATE{columns} ON {table} TO cyclone_api")
    for table, grant in {"assets":"SELECT","risk_assessments":"SELECT","channels":"SELECT",
        "alert_rules":"SELECT,UPDATE(checked)","alerts":"SELECT,INSERT,UPDATE(status)",
        "outbox":"SELECT,INSERT,UPDATE","attempts":"INSERT","events":"INSERT",
        "usage_month":"SELECT,INSERT,UPDATE","jobs":"SELECT,INSERT,UPDATE"}.items():
        q(f"CREATE POLICY worker ON {table} TO cyclone_worker USING ({assigned})")
        q(f"GRANT {grant} ON {table} TO cyclone_worker")
    q("CREATE POLICY worker ON organizations FOR SELECT TO cyclone_worker USING ("+assigned.replace("org_id=","id=").replace("AND org_id IN","AND id IN")+")")
    q("GRANT SELECT ON organizations,storms TO cyclone_worker")


def downgrade():
    raise RuntimeError("Forward recovery only")
