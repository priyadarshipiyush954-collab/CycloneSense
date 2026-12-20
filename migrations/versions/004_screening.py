"""Version-bound, append-only tenant assessments."""
from alembic import op

revision = "004"
down_revision = "003"


def upgrade():
    sql = op.execute
    sql("""CREATE TABLE risk_assessments (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL REFERENCES organizations,
      actor uuid NOT NULL REFERENCES users, request_id uuid NOT NULL,
      asset_id uuid NOT NULL, asset_version int NOT NULL, storm_id uuid NOT NULL REFERENCES storms,
      snapshot_id uuid NOT NULL REFERENCES source_snapshots, prediction_id uuid,
      kind text NOT NULL CHECK(kind IN ('current','historical','prediction')),
      CHECK((kind='prediction')=(prediction_id IS NOT NULL)),
      radius_km double precision NOT NULL CHECK(radius_km BETWEEN 1 AND 2000),
      distance_km double precision NOT NULL CHECK(distance_km BETWEEN 0 AND 20100),
      generated_at timestamptz NOT NULL DEFAULT now(), evidence jsonb NOT NULL,
      FOREIGN KEY(org_id,asset_id,asset_version) REFERENCES asset_versions(org_id,asset_id,version),
      FOREIGN KEY(org_id,prediction_id,storm_id) REFERENCES model_predictions(org_id,id,storm_id))""")
    sql("CREATE INDEX assessment_recent ON risk_assessments(org_id,generated_at)")
    sql("CREATE INDEX assessment_asset ON risk_assessments(org_id,asset_id,generated_at)")
    sql("CREATE INDEX asset_geography ON assets USING gist((position::geography)) WHERE NOT archived")
    sql("ALTER TABLE risk_assessments ENABLE ROW LEVEL SECURITY")
    sql("ALTER TABLE risk_assessments FORCE ROW LEVEL SECURITY")
    sql("GRANT SELECT,INSERT ON risk_assessments TO cyclone_api")
    sql("""CREATE POLICY assessment_read ON risk_assessments FOR SELECT TO cyclone_api USING
      (org_id=nullif(current_setting('app.org',true),'')::uuid AND org_id IN (SELECT org_id FROM organization_memberships))""")
    sql("""CREATE POLICY assessment_write ON risk_assessments FOR INSERT TO cyclone_api WITH CHECK
      (org_id=nullif(current_setting('app.org',true),'')::uuid AND (org_id,actor) IN
       (SELECT org_id,user_id FROM organization_memberships WHERE role IN ('owner','analyst')))""")


def downgrade():
    raise RuntimeError("Forward recovery only")
