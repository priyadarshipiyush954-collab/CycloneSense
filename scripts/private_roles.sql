-- Explicit post-006 setup for a dedicated database, never the runtime role.
BEGIN;
DO $$
BEGIN
 IF (SELECT version_num FROM alembic_version) IS DISTINCT FROM '006'
   OR (SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user)
   OR current_user IN ('cyclone_api','cyclone_worker','cyclone_import') THEN
   RAISE EXCEPTION 'expected restricted migration owner on 006';
 END IF;
END $$;
SET LOCAL createrole_self_grant = 'set';
CREATE ROLE cyclone_identity NOLOGIN NOINHERIT NOBYPASSRLS;
GRANT USAGE, CREATE ON SCHEMA public TO cyclone_identity;
GRANT SELECT ON users, organizations, profiles, organization_memberships, invites, machine_keys TO cyclone_identity;
GRANT INSERT ON users, organization_memberships, events TO cyclone_identity;
GRANT DELETE ON organization_memberships TO cyclone_identity;
GRANT UPDATE(role) ON organization_memberships TO cyclone_identity;
GRANT UPDATE(closed) ON invites TO cyclone_identity;
GRANT UPDATE(revoked) ON machine_keys TO cyclone_identity;
CREATE POLICY identity_read ON organizations FOR SELECT TO cyclone_identity USING (true);
CREATE POLICY identity_users ON users TO cyclone_identity USING (true);
CREATE POLICY identity_members ON organization_memberships TO cyclone_identity USING (true);
CREATE POLICY identity_invites ON invites TO cyclone_identity USING
  (issuer=current_setting('app.iss',true) AND recipient=current_setting('app.sub',true));
CREATE POLICY identity_keys ON machine_keys TO cyclone_identity USING (true);
CREATE POLICY identity_event ON events FOR INSERT TO cyclone_identity WITH CHECK (action='invite.accept');
DO $$
DECLARE f text;
BEGIN
 FOREACH f IN ARRAY ARRAY['active_owner(uuid)','roster(uuid)','revise_member(uuid,uuid,text)',
                           'accept_invite(text,uuid)','machine(text)']
 LOOP
   EXECUTE 'ALTER FUNCTION public.' || f || ' SET search_path = pg_catalog, public, pg_temp';
   EXECUTE 'ALTER FUNCTION public.' || f || ' OWNER TO cyclone_identity';
 END LOOP;
END $$;
REVOKE CREATE ON SCHEMA public FROM cyclone_identity;
REVOKE SET OPTION FOR cyclone_identity FROM CURRENT_USER;
COMMIT;
