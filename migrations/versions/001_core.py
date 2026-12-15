"""Enterprise schema. Forward recovery only. Run as separate migration owner."""
from alembic import op

revision = "001"
down_revision = None

POINT = """
 lat double precision NOT NULL CHECK(lat BETWEEN -90 AND 90),
 lon double precision NOT NULL CHECK(lon BETWEEN -180 AND 180),
 position geometry(Point,4326) GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(lon,lat),4326)) STORED
"""
ID = "id uuid PRIMARY KEY DEFAULT gen_random_uuid()"
ORG = "org_id uuid NOT NULL REFERENCES organizations(id)"


def upgrade():
    sql = op.execute
    sql("CREATE EXTENSION IF NOT EXISTS postgis")
    sql("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
    sql("CREATE ROLE cyclone_api LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS")
    sql("CREATE ROLE cyclone_import LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS")
    sql(f"CREATE TABLE organizations ({ID}, name varchar(120) NOT NULL)")
    sql(f"CREATE TABLE users ({ID}, issuer text NOT NULL, subject text NOT NULL, UNIQUE(issuer,subject))")
    sql(f"""CREATE TABLE organization_memberships ({ORG}, user_id uuid REFERENCES users,
        role text NOT NULL CHECK(role IN ('owner','analyst','viewer')), PRIMARY KEY(org_id,user_id))""")
    sql("CREATE INDEX member_user ON organization_memberships(user_id)")
    sql(f"""CREATE TABLE assets ({ID}, {ORG}, name varchar(100) NOT NULL CHECK(length(trim(name))>0),
        kind text NOT NULL CHECK(kind IN ('Port','Warehouse','Logistics terminal','Industrial facility','Coastal infrastructure')),
        {POINT}, version int NOT NULL DEFAULT 1 CHECK(version>0), created_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now(), archived boolean NOT NULL DEFAULT false, UNIQUE(org_id,id))""")
    for table in ("asset_versions", "audit_logs"):
        detail = ("version int NOT NULL, document jsonb NOT NULL, UNIQUE(org_id,asset_id,version)"
                  if table == "asset_versions" else "action text NOT NULL, request_id uuid NOT NULL")
        sql(f"""CREATE TABLE {table} ({ID}, {ORG}, asset_id uuid NOT NULL, actor uuid NOT NULL REFERENCES users,
            created_at timestamptz NOT NULL DEFAULT now(), {detail},
            FOREIGN KEY(org_id,asset_id) REFERENCES assets(org_id,id))""")
    sql("CREATE INDEX audit_org ON audit_logs(org_id,created_at)")
    identity = "issuer=current_setting('app.iss',true) AND subject=current_setting('app.sub',true)"
    policies = {
        "users": identity,
        "organization_memberships": "user_id IN (SELECT id FROM users)",
        "organizations": "id IN (SELECT org_id FROM organization_memberships)",
    }
    tenant = """org_id=nullif(current_setting('app.org',true),'')::uuid
        AND org_id IN (SELECT org_id FROM organization_memberships)"""
    writer = tenant + " AND org_id IN (SELECT org_id FROM organization_memberships WHERE role IN ('owner','analyst'))"
    for table in [*policies, "assets", "asset_versions", "audit_logs"]:
        sql(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        sql(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        sql(f"CREATE POLICY visible ON {table} FOR SELECT TO cyclone_api USING ({policies.get(table,tenant)})")
        sql(f"GRANT SELECT ON {table} TO cyclone_api")
        if table not in policies:
            sql(f"CREATE POLICY add_record ON {table} FOR INSERT TO cyclone_api WITH CHECK ({writer})")
            sql(f"GRANT INSERT ON {table} TO cyclone_api")
    sql(f"CREATE POLICY revise ON assets FOR UPDATE TO cyclone_api USING ({writer}) WITH CHECK ({writer})")
    sql("GRANT UPDATE(name,kind,lat,lon,version,updated_at,archived) ON assets TO cyclone_api")
    sql(f"""CREATE TABLE data_sources ({ID}, code text UNIQUE NOT NULL, provider text NOT NULL, product text NOT NULL,
        scope text NOT NULL, classification text NOT NULL, method text NOT NULL, schema_name text NOT NULL,
        data_types text NOT NULL, ttl_minutes int CHECK(ttl_minutes>0), rights text NOT NULL DEFAULT 'pending',
        authorization_status text NOT NULL DEFAULT 'pending', eligible boolean NOT NULL DEFAULT false)""")
    source = "source_id uuid NOT NULL REFERENCES data_sources"
    sql(f"""CREATE TABLE source_snapshots ({ID}, {source}, checksum char(64) NOT NULL, content_type text NOT NULL,
        received_at timestamptz NOT NULL, UNIQUE(source_id,checksum), UNIQUE(source_id,id))""")
    sql(f"""CREATE TABLE ingestion_runs ({ID}, {source}, attempted_at timestamptz NOT NULL, ended_at timestamptz,
        snapshot_id uuid, accepted int NOT NULL DEFAULT 0 CHECK(accepted>=0), rejected int NOT NULL DEFAULT 0 CHECK(rejected>=0),
        failure text, FOREIGN KEY(source_id,snapshot_id) REFERENCES source_snapshots(source_id,id))""")
    sql("CREATE INDEX run_source ON ingestion_runs(source_id,attempted_at)")
    sql(f"""CREATE TABLE feed_health ({source} PRIMARY KEY, last_attempt timestamptz NOT NULL,
        last_success timestamptz, source_time timestamptz, deadline timestamptz, snapshot_id uuid,
        complete boolean NOT NULL DEFAULT false, absence boolean NOT NULL DEFAULT false,
        last_count int CHECK(last_count>=0), failure text, policy text NOT NULL,
        FOREIGN KEY(source_id,snapshot_id) REFERENCES source_snapshots(source_id,id))""")
    sql(f"CREATE TABLE storms ({ID}, {source}, external_id text NOT NULL, name text NOT NULL, basin text, UNIQUE(source_id,external_id))")
    sql("CREATE TABLE storm_aliases (storm_id uuid REFERENCES storms, alias text, PRIMARY KEY(storm_id,alias))")
    sql(f"""CREATE TABLE observations ({ID}, storm_id uuid NOT NULL REFERENCES storms, snapshot_id uuid NOT NULL REFERENCES source_snapshots,
        record_key text NOT NULL, revision text, fingerprint char(64) NOT NULL, source_ref text, observed_at timestamptz,
        issued_at timestamptz, accepted_at timestamptz NOT NULL DEFAULT now(), {POINT},
        wind_original double precision CHECK(wind_original>=0 AND wind_original<'Infinity'), wind_unit text, averaging text,
        wind_kt double precision CHECK(wind_kt BETWEEN 0 AND 300), pressure_hpa double precision CHECK(pressure_hpa BETWEEN 700 AND 1100),
        qc text NOT NULL, UNIQUE(storm_id,record_key,fingerprint))""")
    sql("CREATE INDEX observation_time ON observations(storm_id,observed_at)")
    sql(f"""CREATE TABLE forecasts ({ID}, storm_id uuid NOT NULL REFERENCES storms, snapshot_id uuid NOT NULL REFERENCES source_snapshots,
        issued_at timestamptz, generated_at timestamptz, revision text NOT NULL, UNIQUE(storm_id,snapshot_id,revision))""")
    sql(f"""CREATE TABLE forecast_points (forecast_id uuid REFERENCES forecasts, valid_at timestamptz,
        {POINT}, wind_kt double precision CHECK(wind_kt BETWEEN 0 AND 300), PRIMARY KEY(forecast_id,valid_at))""")
    for table in ("assets","observations","forecast_points"):
        sql(f"CREATE INDEX {table}_geo ON {table} USING gist(position)")
    shared = "data_sources,source_snapshots,ingestion_runs,feed_health,storms,storm_aliases,observations,forecasts,forecast_points"
    sql(f"GRANT SELECT ON {shared},alembic_version TO cyclone_api,cyclone_import")
    sql("GRANT INSERT ON source_snapshots,ingestion_runs,feed_health,storms,storm_aliases,observations TO cyclone_import")
    sql("GRANT UPDATE ON ingestion_runs,feed_health,storms TO cyclone_import")


def downgrade():
    raise RuntimeError("Forward only. Restore a tested backup into an isolated database.")
