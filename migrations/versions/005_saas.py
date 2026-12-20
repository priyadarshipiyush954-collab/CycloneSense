"""Tenant administration, constrained identity operations and shared counters."""
from alembic import op

revision = "005"
down_revision = "004"


def upgrade():
    q = op.execute
    q("""CREATE TABLE profiles(name text PRIMARY KEY, limits jsonb NOT NULL)""")
    for name, n in (("Demo",1),("Pilot",5),("Enterprise",20)):
        q(f"""INSERT INTO profiles VALUES ('{name}',jsonb_build_object(
          'assets',{20*n},'members',{10*n},'keys',{4*n},'rules',{10*n},
          'predictions',{100*n},'assessments',{200*n},'reports',{50*n},
          'requests',{5000*n},'deliveries',{500*n}))""")
    q("GRANT SELECT ON profiles TO cyclone_api")
    q("ALTER TABLE organizations ADD COLUMN plan text REFERENCES profiles NOT NULL DEFAULT 'Demo'")
    q("""CREATE POLICY manage ON organizations FOR UPDATE TO cyclone_api USING
        (id=nullif(current_setting('app.org',true),'')::uuid AND id IN
         (SELECT org_id FROM organization_memberships WHERE role='owner'))""")
    q("GRANT UPDATE(name,plan) ON organizations TO cyclone_api")
    q("""CREATE TABLE sessions (digest text PRIMARY KEY, issuer text NOT NULL, subject text NOT NULL,
         csrf text NOT NULL, expires timestamptz NOT NULL)""")
    q("""CREATE TABLE login_flows (digest text PRIMARY KEY, nonce text NOT NULL, verifier text NOT NULL,
         expires timestamptz NOT NULL DEFAULT now()+interval '5 minutes')""")
    q("""CREATE TABLE buckets (digest text PRIMARY KEY, minute bigint NOT NULL, hits integer NOT NULL)""")
    for t in ("sessions","login_flows","buckets"):
        q(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY")
        q(f"ALTER TABLE {t} FORCE ROW LEVEL SECURITY")
        q(f"CREATE POLICY exact ON {t} TO cyclone_api USING (digest=current_setting('app.digest',true))")
        q(f"GRANT SELECT,INSERT,DELETE,UPDATE ON {t} TO cyclone_api")
    for table, fields in {
        "invites":"""recipient text NOT NULL, issuer text NOT NULL, digest text UNIQUE NOT NULL,
          role text CHECK(role IN ('owner','analyst','viewer')), expires timestamptz NOT NULL, closed boolean DEFAULT false""",
        "machine_keys":"""actor uuid REFERENCES users, prefix text UNIQUE NOT NULL, digest text NOT NULL,
          scopes text[] NOT NULL, expires timestamptz NOT NULL, revoked boolean DEFAULT false, last_used timestamptz""",
        "usage_month":"""period date NOT NULL, metric text NOT NULL, used int NOT NULL, UNIQUE(org_id,period,metric)""",
        "events":"""actor uuid REFERENCES users, action text NOT NULL, resource uuid, request_id uuid NOT NULL,
          principal uuid, outcome text NOT NULL DEFAULT 'success'"""
    }.items():
        q(f"""CREATE TABLE {table}(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            org_id uuid NOT NULL REFERENCES organizations, created_at timestamptz NOT NULL DEFAULT now(), {fields})""")
        q(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        q(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        guard = "org_id=nullif(current_setting('app.org',true),'')::uuid AND org_id IN (SELECT org_id FROM organization_memberships"
        guard += " WHERE role='owner')" if table in ("invites","machine_keys") else ")"
        q(f"CREATE POLICY tenant ON {table} TO cyclone_api USING ({guard})")
        grants = "SELECT,INSERT" if table=="events" else "SELECT,INSERT,UPDATE"
        q(f"GRANT {grants} ON {table} TO cyclone_api")
    q("""CREATE FUNCTION active_owner(o uuid) RETURNS boolean LANGUAGE sql SECURITY DEFINER
      SET search_path=pg_catalog,public AS $$
        SELECT EXISTS(SELECT FROM organization_memberships m JOIN users u ON u.id=m.user_id
          WHERE m.org_id=o AND m.role='owner' AND u.issuer=current_setting('app.iss',true)
          AND u.subject=current_setting('app.sub',true) AND o=nullif(current_setting('app.org',true),'')::uuid)
      $$""")
    q("""CREATE FUNCTION roster(o uuid) RETURNS TABLE(member uuid,subject text,role text)
      LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
      SELECT u.id,u.subject,m.role FROM organization_memberships m JOIN users u ON m.user_id=u.id
      WHERE m.org_id=o AND active_owner(o) ORDER BY u.id LIMIT 100 $$""")
    q("""CREATE FUNCTION revise_member(o uuid, target uuid, desired text) RETURNS bool
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
      BEGIN
        PERFORM pg_advisory_xact_lock(hashtextextended(o::text,0));
        IF NOT active_owner(o) OR NOT EXISTS(SELECT FROM organization_memberships WHERE org_id=o AND user_id=target)
          THEN RETURN false; END IF;
        IF NOT EXISTS(SELECT FROM organization_memberships WHERE org_id=o AND user_id<>target AND role='owner')
          THEN RETURN false; END IF;
        UPDATE machine_keys SET revoked=true WHERE org_id=o AND actor=target;
        IF desired IS NULL THEN DELETE FROM organization_memberships WHERE org_id=o AND user_id=target;
        ELSE UPDATE organization_memberships SET role=desired WHERE org_id=o AND user_id=target; END IF;
        RETURN true;
      END $$""")
    q("""CREATE FUNCTION accept_invite(d text, req uuid) RETURNS uuid
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
      DECLARE i invites; a uuid;
      BEGIN
        SELECT * INTO i FROM invites WHERE digest=d AND NOT closed AND expires>clock_timestamp()
          AND issuer=current_setting('app.iss',true) AND recipient=current_setting('app.sub',true) FOR UPDATE;
        IF NOT FOUND THEN RETURN NULL; END IF;
        PERFORM pg_advisory_xact_lock(hashtextextended(i.org_id::text,0));
        IF (SELECT count(*) FROM organization_memberships WHERE org_id=i.org_id)>=
          (SELECT (limits->>'members')::int FROM organizations JOIN profiles ON plan=profiles.name WHERE organizations.id=i.org_id)
          THEN RETURN NULL; END IF;
        INSERT INTO users(issuer,subject) VALUES(i.issuer,i.recipient) ON CONFLICT DO NOTHING;
        SELECT id INTO a FROM users WHERE issuer=i.issuer AND subject=i.recipient;
        INSERT INTO organization_memberships VALUES(i.org_id,a,i.role);
        UPDATE invites SET closed=true WHERE id=i.id;
        INSERT INTO events(org_id,actor,action,resource,request_id) VALUES(i.org_id,a,'invite.accept',i.id,req);
        RETURN i.org_id;
      END $$""")
    q("""CREATE FUNCTION machine(p text) RETURNS TABLE(id uuid,org uuid,digest text,scopes text[],issuer text,subject text)
      LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
        SELECT k.id,k.org_id,k.digest,k.scopes,u.issuer,u.subject FROM machine_keys k
        JOIN users u ON u.id=k.actor JOIN organization_memberships m ON m.org_id=k.org_id AND m.user_id=k.actor
        WHERE k.prefix=p AND NOT k.revoked AND k.expires>now() AND m.role='owner' $$""")
    for f in ("active_owner(uuid)","roster(uuid)","revise_member(uuid,uuid,text)","accept_invite(text,uuid)","machine(text)"):
        q(f"REVOKE ALL ON FUNCTION {f} FROM PUBLIC")
        q(f"GRANT EXECUTE ON FUNCTION {f} TO cyclone_api")


def downgrade():
    raise RuntimeError("Forward recovery only")
