"""Source registry and immutable publication membership."""
from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("""INSERT INTO data_sources(code,provider,product,scope,classification,method,schema_name,data_types,ttl_minutes)
    VALUES
    ('gdacs','GDACS','cyclone-events','Worldwide capped TC search','provider_reported','https','GeoJSON','events',30),
    ('gdacs-demo','GDACS fixture','synthetic-events','Fixture only','synthetic_example','fixture','GeoJSON','events',30),
    ('ibtracs','NOAA','IBTrACS replay subset','NI historical subset','historical_best_track','pinned file','demo-storms-v1','best track',NULL),
    ('imd','IMD / RSMC New Delhi','Candidate advisory','North Indian Ocean','candidate','unavailable','unknown','advisories',NULL),
    ('gibs','NASA GIBS','Imagery','Layer dependent','visualization','display only','WMTS','imagery',NULL),
    ('incois','INCOIS','Marine candidate','Unknown','candidate','unavailable','unknown','marine',NULL),
    ('copernicus','Copernicus Marine','Marine candidate','Unknown','candidate','unavailable','unknown','marine',NULL)""")
    op.execute("""CREATE TABLE snapshot_observations(
       snapshot_id uuid REFERENCES source_snapshots, observation_id uuid REFERENCES observations,
       PRIMARY KEY(snapshot_id,observation_id))""")
    op.execute("GRANT SELECT ON snapshot_observations TO cyclone_api,cyclone_import")
    op.execute("GRANT INSERT ON snapshot_observations TO cyclone_import")
    op.execute("ALTER TABLE observations ADD COLUMN provider_updated_at timestamptz")
    op.execute("ALTER TABLE observations ADD COLUMN pressure_original double precision CHECK(pressure_original BETWEEN 700 AND 1100)")
    op.execute("ALTER TABLE observations ADD COLUMN pressure_unit text CHECK(pressure_unit='hPa')")


def downgrade():
    raise RuntimeError("Forward recovery only")
