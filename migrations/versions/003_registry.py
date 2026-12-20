"""Read-only registry. The application cannot authorize weights."""
from alembic import op

revision = "003"
down_revision = "002"


def upgrade():
    sql = op.execute
    sql("""CREATE TABLE model_versions(
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(), code text UNIQUE NOT NULL,
        family text NOT NULL, runtime text NOT NULL, artifact_sha256 char(64), format text,
        input_schema text NOT NULL, output_schema text NOT NULL, preprocessing text,
        dataset text, training_revision text, validation text DEFAULT 'unverified' NOT NULL,
        eligible boolean NOT NULL DEFAULT false CHECK(NOT eligible), limitation text NOT NULL,
        created_at timestamptz DEFAULT now() NOT NULL)""")
    sql("""INSERT INTO model_versions(code,family,runtime,artifact_sha256,format,input_schema,output_schema,preprocessing,limitation)
      VALUES ('numpy','Trajectory GRU','numpy','b4158aca12e12a422adcd3435c268e5a780c440a5b30af8a6f7ada2c246d7295','npz','four-fixes-v1','eight-leads-v1','sequence_dataset-v1','Experimental. Uncalibrated radii.'),
      ('torch','Trajectory GRU','torch','42271c76669a7acd69056a06663460b6095ccfdefe931350cda1e755638f2126','pt','four-fixes-v1','eight-leads-v1','sequence_dataset-v1','Separate restricted CPU runtime.'),
      ('motion','Motion extrapolation','numpy',NULL,NULL,'timed fixes','eight-leads-v1','sequence_dataset-v1','Heuristic only.'),
      ('wind','Model A ResNet-18','torch',NULL,NULL,'infrared image','wind kt',NULL,'Unavailable. Artifact custody unresolved.'),
      ('morphology','Image morphology','image statistics',NULL,NULL,'image','heuristic scores',NULL,'No learned classification.')""")
    sql("""CREATE TABLE model_evaluations(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      version_id uuid NOT NULL REFERENCES model_versions, revision char(40) NOT NULL,
      evidence jsonb NOT NULL, created_at timestamptz DEFAULT now(), UNIQUE(version_id,revision))""")
    sql("""CREATE TABLE model_predictions(
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL REFERENCES organizations,
      storm_id uuid NOT NULL REFERENCES storms, version_id uuid NOT NULL REFERENCES model_versions,
      actor uuid NOT NULL REFERENCES users, request_id uuid NOT NULL,
      method text NOT NULL CHECK(method IN ('trained-sequence-model','physics-extrapolation')),
      generated_at timestamptz NOT NULL, evidence jsonb NOT NULL, UNIQUE(org_id,id,storm_id))""")
    sql("GRANT SELECT ON model_versions,model_evaluations TO cyclone_api")
    sql("CREATE INDEX predictions_recent ON model_predictions(org_id,generated_at)")
    sql("ALTER TABLE model_predictions ENABLE ROW LEVEL SECURITY")
    sql("ALTER TABLE model_predictions FORCE ROW LEVEL SECURITY")
    sql("GRANT SELECT,INSERT ON model_predictions TO cyclone_api")
    sql("""CREATE POLICY prediction_read ON model_predictions FOR SELECT TO cyclone_api USING
      (org_id=nullif(current_setting('app.org',true),'')::uuid AND org_id IN (SELECT org_id FROM organization_memberships))""")
    sql("""CREATE POLICY prediction_write ON model_predictions FOR INSERT TO cyclone_api WITH CHECK
      (org_id=nullif(current_setting('app.org',true),'')::uuid AND (org_id,actor) IN
        (SELECT org_id,user_id FROM organization_memberships WHERE role IN ('owner','analyst')))""")


def downgrade():
    raise RuntimeError("Forward recovery only")
