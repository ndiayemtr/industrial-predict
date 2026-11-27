BEGIN;
CREATE ROLE rbac03q_owner_20261124a NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS;
CREATE ROLE rbac03q_app_20261124a NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS;
CREATE SCHEMA rbac03q_20261124a AUTHORIZATION rbac03q_owner_20261124a;
SET LOCAL ROLE rbac03q_owner_20261124a;

CREATE TABLE rbac03q_20261124a.companies (
	id SERIAL NOT NULL, 
	name VARCHAR(150) NOT NULL, 
	code VARCHAR(50) NOT NULL, 
	description TEXT, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
)

;
CREATE UNIQUE INDEX ix_rbac03q_20261124a_companies_code ON rbac03q_20261124a.companies (code);
CREATE INDEX ix_rbac03q_20261124a_companies_id ON rbac03q_20261124a.companies (id);

CREATE TABLE rbac03q_20261124a.local_login_buckets (
	bucket VARCHAR(64) NOT NULL, 
	window_started TIMESTAMP WITH TIME ZONE NOT NULL, 
	attempts INTEGER NOT NULL, 
	PRIMARY KEY (bucket), 
	CONSTRAINT ck_local_login_buckets_attempts CHECK (attempts > 0)
)

;
CREATE INDEX ix_rbac03q_20261124a_local_login_buckets_window_started ON rbac03q_20261124a.local_login_buckets (window_started);

CREATE TABLE rbac03q_20261124a.local_users (
	id SERIAL NOT NULL, 
	state VARCHAR(16) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_local_users_positive_id CHECK (id > 0), 
	CONSTRAINT ck_local_users_state CHECK (state IN ('active', 'suspended'))
)

;

CREATE TABLE rbac03q_20261124a.company_memberships (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	company_id INTEGER NOT NULL, 
	state VARCHAR(16) NOT NULL, 
	role VARCHAR(32) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_company_memberships_positive_company_id CHECK (company_id > 0), 
	CONSTRAINT ck_company_memberships_positive_id CHECK (id > 0), 
	CONSTRAINT ck_company_memberships_role CHECK (role IN ('reader', 'technician', 'company_admin')), 
	CONSTRAINT ck_company_memberships_state CHECK (state IN ('active', 'inactive')), 
	CONSTRAINT fk_company_memberships_company FOREIGN KEY(company_id) REFERENCES rbac03q_20261124a.companies (id) ON DELETE RESTRICT, 
	CONSTRAINT fk_company_memberships_user FOREIGN KEY(user_id) REFERENCES rbac03q_20261124a.local_users (id) ON DELETE RESTRICT, 
	CONSTRAINT uq_company_memberships_id_role UNIQUE (id, role), 
	CONSTRAINT uq_company_memberships_user_company UNIQUE (user_id, company_id)
)

;
CREATE INDEX ix_rbac03q_20261124a_company_memberships_company_id ON rbac03q_20261124a.company_memberships (company_id);

CREATE TABLE rbac03q_20261124a.external_identities (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	issuer VARCHAR(2048) NOT NULL, 
	subject VARCHAR(2048) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_external_identities_issuer CHECK (issuer <> '' AND issuer = trim(issuer)), 
	CONSTRAINT ck_external_identities_key_bytes CHECK (octet_length(issuer) + octet_length(subject) <= 2048), 
	CONSTRAINT ck_external_identities_positive_id CHECK (id > 0), 
	CONSTRAINT ck_external_identities_subject CHECK (subject <> '' AND subject = trim(subject)), 
	CONSTRAINT fk_external_identities_user FOREIGN KEY(user_id) REFERENCES rbac03q_20261124a.local_users (id) ON DELETE RESTRICT, 
	CONSTRAINT uq_external_identities_id_user UNIQUE (id, user_id), 
	CONSTRAINT uq_external_identities_key UNIQUE (issuer, subject)
)

;
CREATE INDEX ix_rbac03q_20261124a_external_identities_user_id ON rbac03q_20261124a.external_identities (user_id);

CREATE TABLE rbac03q_20261124a.application_sessions (
	secret_digest VARCHAR(64) NOT NULL, 
	csrf_digest VARCHAR(64) NOT NULL, 
	user_id INTEGER NOT NULL, 
	external_identity_id INTEGER NOT NULL, 
	authenticated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	last_activity_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	absolute_expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	idle_timeout_seconds INTEGER NOT NULL, 
	absolute_timeout_seconds INTEGER NOT NULL, 
	revoked_at TIMESTAMP WITH TIME ZONE, 
	replaced_by VARCHAR(64), 
	contract_version VARCHAR(32) NOT NULL, 
	CONSTRAINT pk_application_sessions PRIMARY KEY (secret_digest), 
	CONSTRAINT ck_application_sessions_absolute_expiry CHECK (absolute_expires_at = authenticated_at + absolute_timeout_seconds * interval '1 second'), 
	CONSTRAINT ck_application_sessions_contract CHECK (contract_version = 'b2b-session-v1'), 
	CONSTRAINT ck_application_sessions_csrf_digest_hex CHECK (csrf_digest ~ '^[0-9a-f]{64}$'), 
	CONSTRAINT ck_application_sessions_policy CHECK (idle_timeout_seconds > 0 AND absolute_timeout_seconds >= idle_timeout_seconds), 
	CONSTRAINT ck_application_sessions_positive_ids CHECK (user_id > 0 AND external_identity_id > 0), 
	CONSTRAINT ck_application_sessions_revocation CHECK (revoked_at IS NULL OR revoked_at >= last_activity_at), 
	CONSTRAINT ck_application_sessions_rotation CHECK (replaced_by IS NULL OR (revoked_at IS NOT NULL AND replaced_by <> secret_digest)), 
	CONSTRAINT ck_application_sessions_secret_digest_hex CHECK (secret_digest ~ '^[0-9a-f]{64}$'), 
	CONSTRAINT ck_application_sessions_times CHECK (authenticated_at <= created_at AND created_at <= last_activity_at AND last_activity_at < absolute_expires_at), 
	CONSTRAINT fk_application_sessions_external_identity_user FOREIGN KEY(external_identity_id, user_id) REFERENCES rbac03q_20261124a.external_identities (id, user_id) ON DELETE RESTRICT, 
	CONSTRAINT fk_application_sessions_replacement FOREIGN KEY(replaced_by) REFERENCES rbac03q_20261124a.application_sessions (secret_digest) ON DELETE RESTRICT, 
	CONSTRAINT fk_application_sessions_user FOREIGN KEY(user_id) REFERENCES rbac03q_20261124a.local_users (id) ON DELETE RESTRICT
)

;
CREATE INDEX ix_application_sessions_expiry ON rbac03q_20261124a.application_sessions (absolute_expires_at);
CREATE INDEX ix_application_sessions_user ON rbac03q_20261124a.application_sessions (user_id, secret_digest);

CREATE TABLE rbac03q_20261124a.company_invitations (
	id UUID NOT NULL, 
	company_id INTEGER NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	author_id INTEGER NOT NULL, 
	requested_role VARCHAR(32), 
	secret_digest VARCHAR(64) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	state VARCHAR(16) NOT NULL, 
	accepted_at TIMESTAMP WITH TIME ZONE, 
	accepted_by INTEGER, 
	membership_id INTEGER, 
	delivery_state VARCHAR(24) NOT NULL, 
	delivery_requested_at TIMESTAMP WITH TIME ZONE, 
	transport_accepted_at TIMESTAMP WITH TIME ZONE, 
	delivery_channel_id VARCHAR(64), 
	email_verified_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_invitations_acceptance CHECK ((state = 'accepted' AND requested_role IS NOT NULL AND accepted_at IS NOT NULL AND accepted_by IS NOT NULL AND accepted_by > 0 AND membership_id IS NOT NULL AND membership_id > 0 AND created_at <= accepted_at AND accepted_at < expires_at) OR (state <> 'accepted' AND accepted_at IS NULL AND accepted_by IS NULL AND membership_id IS NULL)), 
	CONSTRAINT ck_invitations_delivery_acceptance CHECK ((delivery_state='transport_accepted' AND transport_accepted_at IS NOT NULL AND delivery_channel_id IS NOT NULL AND delivery_requested_at <= transport_accepted_at AND transport_accepted_at < expires_at) OR (delivery_state<>'transport_accepted' AND transport_accepted_at IS NULL AND delivery_channel_id IS NULL)), 
	CONSTRAINT ck_invitations_delivery_request CHECK ((delivery_state='created' AND delivery_requested_at IS NULL) OR (delivery_state<>'created' AND delivery_requested_at IS NOT NULL AND created_at <= delivery_requested_at AND delivery_requested_at < expires_at)), 
	CONSTRAINT ck_invitations_delivery_state CHECK (delivery_state IN ('created','requested','transport_accepted','failed')), 
	CONSTRAINT ck_invitations_digest CHECK (length(secret_digest) = 64 AND secret_digest ~ '^[0-9a-f]{64}$'), 
	CONSTRAINT ck_invitations_email CHECK (email = lower(trim(email)) AND length(email) BETWEEN 3 AND 254), 
	CONSTRAINT ck_invitations_email_verification CHECK (email_verified_at IS NULL OR (delivery_state='transport_accepted' AND transport_accepted_at <= email_verified_at AND email_verified_at < expires_at)), 
	CONSTRAINT ck_invitations_positive_ids CHECK (company_id > 0 AND author_id > 0), 
	CONSTRAINT ck_invitations_role CHECK (requested_role IS NULL OR requested_role IN ('reader','technician','company_admin')), 
	CONSTRAINT ck_invitations_state CHECK (state IN ('pending','accepted','expired','revoked')), 
	CONSTRAINT ck_invitations_times CHECK (created_at < expires_at), 
	FOREIGN KEY(accepted_by) REFERENCES rbac03q_20261124a.local_users (id) ON DELETE RESTRICT, 
	FOREIGN KEY(author_id) REFERENCES rbac03q_20261124a.local_users (id) ON DELETE RESTRICT, 
	FOREIGN KEY(company_id) REFERENCES rbac03q_20261124a.companies (id) ON DELETE RESTRICT, 
	FOREIGN KEY(membership_id) REFERENCES rbac03q_20261124a.company_memberships (id) ON DELETE RESTRICT, 
	UNIQUE (secret_digest)
)

;
CREATE UNIQUE INDEX uq_invitations_pending_recipient ON rbac03q_20261124a.company_invitations (company_id, email) WHERE state = 'pending';

CREATE TABLE rbac03q_20261124a.local_credentials (
	user_id INTEGER NOT NULL, 
	credential_id UUID NOT NULL, 
	external_identity_id INTEGER NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	password_hash VARCHAR(512) NOT NULL, 
	PRIMARY KEY (user_id), 
	CONSTRAINT ck_local_credentials_email CHECK (email = lower(trim(email)) AND length(email) BETWEEN 3 AND 254), 
	CONSTRAINT ck_local_credentials_hash CHECK (password_hash LIKE '$argon2id$%%' AND length(password_hash) <= 512), 
	FOREIGN KEY(external_identity_id, user_id) REFERENCES rbac03q_20261124a.external_identities (id, user_id) ON DELETE RESTRICT, 
	FOREIGN KEY(user_id) REFERENCES rbac03q_20261124a.local_users (id) ON DELETE RESTRICT, 
	UNIQUE (credential_id), 
	UNIQUE (email), 
	UNIQUE (external_identity_id)
)

;

CREATE TABLE rbac03q_20261124a.membership_permissions (
	membership_id INTEGER NOT NULL, 
	permission VARCHAR(32) NOT NULL, 
	role VARCHAR(32) NOT NULL, 
	PRIMARY KEY (membership_id, permission), 
	CONSTRAINT ck_membership_permissions_role_cap CHECK ((role IN ('reader', 'technician', 'company_admin') AND permission IN ('companies:read', 'assets:read', 'measurements:read', 'predictions:read')) OR (role IN ('technician', 'company_admin') AND permission = 'maintenance:write') OR (role = 'company_admin' AND permission IN ('memberships:manage', 'predictions:analyze', 'companies:update'))), 
	CONSTRAINT fk_membership_permissions_membership_role FOREIGN KEY(membership_id, role) REFERENCES rbac03q_20261124a.company_memberships (id, role) ON DELETE RESTRICT
)

;

CREATE TABLE rbac03q_20261124a.invitation_identity_proofs (
	session_digest VARCHAR(64) NOT NULL, 
	invitation_id UUID NOT NULL, 
	company_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	credential_id UUID NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	used_at TIMESTAMP WITH TIME ZONE, 
	email_verified_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (session_digest), 
	CONSTRAINT ck_invitation_identity_digest CHECK (session_digest ~ '^[0-9a-f]{64}$'), 
	CONSTRAINT ck_invitation_identity_email CHECK (email = lower(trim(email)) AND length(email) BETWEEN 3 AND 254), 
	CONSTRAINT ck_invitation_identity_email_time CHECK (created_at <= email_verified_at AND email_verified_at < expires_at), 
	CONSTRAINT ck_invitation_identity_ids CHECK (company_id > 0 AND user_id > 0), 
	CONSTRAINT ck_invitation_identity_times CHECK (created_at < expires_at AND expires_at <= created_at + interval '5 minutes'), 
	CONSTRAINT ck_invitation_identity_use CHECK (used_at IS NULL OR (created_at <= used_at AND used_at < expires_at)), 
	FOREIGN KEY(company_id) REFERENCES rbac03q_20261124a.companies (id) ON DELETE RESTRICT, 
	FOREIGN KEY(credential_id) REFERENCES rbac03q_20261124a.local_credentials (credential_id) ON DELETE RESTRICT, 
	FOREIGN KEY(invitation_id) REFERENCES rbac03q_20261124a.company_invitations (id) ON DELETE RESTRICT, 
	FOREIGN KEY(session_digest) REFERENCES rbac03q_20261124a.application_sessions (secret_digest) ON DELETE RESTRICT, 
	FOREIGN KEY(user_id) REFERENCES rbac03q_20261124a.local_users (id) ON DELETE RESTRICT, 
	CONSTRAINT uq_invitation_identity_once UNIQUE (invitation_id)
)

;
CREATE FUNCTION rbac03q_20261124a.auth_mvp_identifier_immutable() RETURNS pg_catalog.trigger
LANGUAGE plpgsql SECURITY INVOKER
SET search_path TO pg_catalog, pg_temp
AS $mvp_identifier$
BEGIN
    IF pg_catalog.to_jsonb(NEW)->TG_ARGV[0] IS DISTINCT FROM pg_catalog.to_jsonb(OLD)->TG_ARGV[0] THEN
        RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='MVP_IDENTIFIER_IMMUTABLE';
    END IF;
    RETURN NEW;
END;
$mvp_identifier$;
REVOKE ALL ON FUNCTION rbac03q_20261124a.auth_mvp_identifier_immutable() FROM PUBLIC;
CREATE TRIGGER auth_mvp_immutable_local_users BEFORE UPDATE OF id ON rbac03q_20261124a.local_users FOR EACH ROW EXECUTE FUNCTION rbac03q_20261124a.auth_mvp_identifier_immutable('id');
ALTER TABLE rbac03q_20261124a.local_users ENABLE ALWAYS TRIGGER auth_mvp_immutable_local_users;
CREATE TRIGGER auth_mvp_immutable_external_identities BEFORE UPDATE OF id ON rbac03q_20261124a.external_identities FOR EACH ROW EXECUTE FUNCTION rbac03q_20261124a.auth_mvp_identifier_immutable('id');
ALTER TABLE rbac03q_20261124a.external_identities ENABLE ALWAYS TRIGGER auth_mvp_immutable_external_identities;
CREATE TRIGGER auth_mvp_immutable_company_memberships BEFORE UPDATE OF id ON rbac03q_20261124a.company_memberships FOR EACH ROW EXECUTE FUNCTION rbac03q_20261124a.auth_mvp_identifier_immutable('id');
ALTER TABLE rbac03q_20261124a.company_memberships ENABLE ALWAYS TRIGGER auth_mvp_immutable_company_memberships;
CREATE TRIGGER auth_mvp_immutable_membership_permissions BEFORE UPDATE OF membership_id ON rbac03q_20261124a.membership_permissions FOR EACH ROW EXECUTE FUNCTION rbac03q_20261124a.auth_mvp_identifier_immutable('membership_id');
ALTER TABLE rbac03q_20261124a.membership_permissions ENABLE ALWAYS TRIGGER auth_mvp_immutable_membership_permissions;
REVOKE ALL ON ALL TABLES IN SCHEMA rbac03q_20261124a FROM PUBLIC;
GRANT USAGE ON SCHEMA rbac03q_20261124a TO rbac03q_app_20261124a;
GRANT SELECT (id, state) ON TABLE rbac03q_20261124a.local_users TO rbac03q_app_20261124a;
GRANT UPDATE (id) ON TABLE rbac03q_20261124a.local_users TO rbac03q_app_20261124a;
GRANT INSERT (state) ON TABLE rbac03q_20261124a.local_users TO rbac03q_app_20261124a;
GRANT SELECT (id, user_id, issuer, subject) ON TABLE rbac03q_20261124a.external_identities TO rbac03q_app_20261124a;
GRANT UPDATE (id) ON TABLE rbac03q_20261124a.external_identities TO rbac03q_app_20261124a;
GRANT INSERT (user_id, issuer, subject) ON TABLE rbac03q_20261124a.external_identities TO rbac03q_app_20261124a;
GRANT SELECT (id, user_id, company_id, state, role) ON TABLE rbac03q_20261124a.company_memberships TO rbac03q_app_20261124a;
GRANT UPDATE (id) ON TABLE rbac03q_20261124a.company_memberships TO rbac03q_app_20261124a;
GRANT INSERT (user_id, company_id, state, role) ON TABLE rbac03q_20261124a.company_memberships TO rbac03q_app_20261124a;
GRANT SELECT (membership_id, permission, role) ON TABLE rbac03q_20261124a.membership_permissions TO rbac03q_app_20261124a;
GRANT UPDATE (membership_id) ON TABLE rbac03q_20261124a.membership_permissions TO rbac03q_app_20261124a;
GRANT SELECT (secret_digest, csrf_digest, user_id, external_identity_id, authenticated_at, created_at, last_activity_at, absolute_expires_at, idle_timeout_seconds, absolute_timeout_seconds, revoked_at, replaced_by, contract_version) ON TABLE rbac03q_20261124a.application_sessions TO rbac03q_app_20261124a;
GRANT INSERT (secret_digest, csrf_digest, user_id, external_identity_id, authenticated_at, created_at, last_activity_at, absolute_expires_at, idle_timeout_seconds, absolute_timeout_seconds, revoked_at, replaced_by, contract_version) ON TABLE rbac03q_20261124a.application_sessions TO rbac03q_app_20261124a;
GRANT UPDATE (last_activity_at, revoked_at, replaced_by) ON TABLE rbac03q_20261124a.application_sessions TO rbac03q_app_20261124a;
GRANT SELECT (user_id, credential_id, external_identity_id, email, password_hash) ON TABLE rbac03q_20261124a.local_credentials TO rbac03q_app_20261124a;
GRANT INSERT (user_id, credential_id, external_identity_id, email, password_hash) ON TABLE rbac03q_20261124a.local_credentials TO rbac03q_app_20261124a;
GRANT SELECT (bucket, window_started, attempts) ON TABLE rbac03q_20261124a.local_login_buckets TO rbac03q_app_20261124a;
GRANT INSERT (bucket, window_started, attempts) ON TABLE rbac03q_20261124a.local_login_buckets TO rbac03q_app_20261124a;
GRANT UPDATE (window_started, attempts) ON TABLE rbac03q_20261124a.local_login_buckets TO rbac03q_app_20261124a;
GRANT DELETE ON TABLE rbac03q_20261124a.local_login_buckets TO rbac03q_app_20261124a;
GRANT SELECT (id, company_id, email, author_id, requested_role, secret_digest, created_at, expires_at, state, accepted_at, accepted_by, membership_id, delivery_state, delivery_requested_at, transport_accepted_at, delivery_channel_id, email_verified_at) ON TABLE rbac03q_20261124a.company_invitations TO rbac03q_app_20261124a;
GRANT INSERT (id, company_id, email, author_id, requested_role, secret_digest, created_at, expires_at, state, accepted_at, accepted_by, membership_id, delivery_state, delivery_requested_at, transport_accepted_at, delivery_channel_id, email_verified_at) ON TABLE rbac03q_20261124a.company_invitations TO rbac03q_app_20261124a;
GRANT UPDATE (state, accepted_at, accepted_by, membership_id, delivery_state, delivery_requested_at, transport_accepted_at, delivery_channel_id, email_verified_at) ON TABLE rbac03q_20261124a.company_invitations TO rbac03q_app_20261124a;
GRANT SELECT (session_digest, invitation_id, company_id, user_id, credential_id, email, created_at, expires_at, used_at, email_verified_at) ON TABLE rbac03q_20261124a.invitation_identity_proofs TO rbac03q_app_20261124a;
GRANT INSERT (session_digest, invitation_id, company_id, user_id, credential_id, email, created_at, expires_at, used_at, email_verified_at) ON TABLE rbac03q_20261124a.invitation_identity_proofs TO rbac03q_app_20261124a;
GRANT UPDATE (used_at) ON TABLE rbac03q_20261124a.invitation_identity_proofs TO rbac03q_app_20261124a;
GRANT SELECT (id, name, code, description, created_at, updated_at) ON TABLE rbac03q_20261124a.companies TO rbac03q_app_20261124a;
GRANT UPDATE (name, code, description, updated_at) ON TABLE rbac03q_20261124a.companies TO rbac03q_app_20261124a;
GRANT USAGE ON SEQUENCE rbac03q_20261124a.local_users_id_seq TO rbac03q_app_20261124a;
GRANT USAGE ON SEQUENCE rbac03q_20261124a.external_identities_id_seq TO rbac03q_app_20261124a;
GRANT USAGE ON SEQUENCE rbac03q_20261124a.company_memberships_id_seq TO rbac03q_app_20261124a;
RESET ROLE;
ROLLBACK;
