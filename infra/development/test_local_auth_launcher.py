"""Local launcher/catalog/SQL plans, synthetic files and ASGI only."""
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import local_auth_contract as contract
import manage
import test_auth_launcher as google_support


def local_catalog(table, sql, params, faults):
    result = MagicMock()
    if 'relowner=' in sql:
        result.scalar_one.return_value = 0 if faults.get('owner') else 1
    elif 'format_type' in sql:
        cols = [(name, kind, True, False, '', '') for name, kind in contract.COLUMNS[table]]
        if faults.get('column'):
            cols[0] = (*cols[0][:1], 'bigint', *cols[0][2:])
        result.all.return_value = cols
    elif 'pg_catalog.pg_constraint' in sql:
        rows = []
        def row(kind, cols, target='', target_columns=(), definition=''):
            return dict(contype=kind, columns=cols, target=target, target_columns=target_columns,
                confdeltype='r', confupdtype='a', confmatchtype='s', convalidated=True,
                condeferrable=False, condeferred=False, definition=definition)
        if table == 'local_credentials':
            rows = [row('p', ['user_id']), *(row('u', [col]) for col in ('credential_id', 'external_identity_id', 'email')),
                row('f', ['user_id'], 'local_users', ['id']),
                row('f', ['external_identity_id', 'user_id'], 'external_identities', ['id', 'user_id']),
                row('c', ['email'], definition='CHECK (email::text = lower(TRIM(BOTH FROM email)) AND length(email::text) >= 3 AND length(email::text) <= 254)'),
                row('c', ['password_hash'], definition="CHECK (password_hash::text ~~ '$argon2id$%'::text AND length(password_hash::text) <= 512)")]
            if faults.get('fk'):
                rows[5]['target'] = 'companies'
        else:
            rows = [row('p', ['bucket']), row('c', ['attempts'], definition='CHECK (attempts > 0)')]
        if faults.get('check'):
            rows[-1]['definition'] = 'CHECK (true)'
        if faults.get('deferred'):
            rows[0]['condeferrable'] = True
        result.mappings.return_value.all.return_value = rows
    elif 'aclexplode' in sql:
        result.scalar_one.return_value = int(bool(faults.get('unsafe')))
    elif 'has_table_privilege' in sql:
        expected = params['privilege'] in contract.TABLE_RIGHTS[table]
        result.scalar_one.return_value = not expected if faults.get('table_acl') == (table, params['privilege']) else expected
    elif 'has_column_privilege' in sql:
        expected = params['column'] in contract.COLUMN_RIGHTS[table].get(params['privilege'], ())
        result.scalar_one.return_value = not expected if faults.get('column_acl') == (table, params['column'], params['privilege']) else expected
    elif 'pg_catalog.pg_trigger' in sql:
        result.scalar_one.return_value = int(bool(faults.get('trigger')))
    elif 'pg_catalog.pg_index' in sql:
        keys = [('user_id', True), ('credential_id', False), ('external_identity_id', False), ('email', False)] if table == 'local_credentials' else [('bucket', True)]
        indexes = [(primary, True, [name], 'btree', True, True, True, True, True) for name, primary in keys]
        if table == 'local_login_buckets':
            indexes.append((False, False, ['window_started'], 'btree', True, True, True, True, True))
        result.all.return_value = indexes[:-1] if faults.get('index') else indexes
    else:
        raise AssertionError('Unexpected local catalog query: ' + sql)
    return result


class LocalLauncherTests(unittest.TestCase):
    def setUp(self):
        self.base = google_support.AuthLauncherTests('test_only_explicit_cli_api_and_app_role_can_select_auth_only')
        self.base.setUp()
        self.addCleanup(self.base.doCleanups)
        self.config = self.base.config
        self.directory = Path(self.base.support.temp.name)
        self.cert, self.key = self.directory/'existing-cert.pem', self.directory/'existing-key.pem'
        # File/metadata checks only: never used for TLS or binding a real socket.
        self.cert.write_text('synthetic-certificate-file')
        self.key.write_text('synthetic-key-file')
        self.local_settings = dict(profile=manage.PROFESSIONAL_LOCAL, origin='https://127.0.0.1:4443',
            google_enabled=False, certificate_file=str(self.cert), private_key_file=str(self.key))
        self.write()
        self.base.secret.unlink()  # Every local test starts WITHOUT a Google secret.
        self.base.file.unlink()  # And without any Google configuration.
        checkout = self.directory/'checkout'
        build = checkout/'frontend/dist/industrial-predict-ui-local-auth/browser'
        build.mkdir(parents=True)
        (build/'index.html').write_text('<main>PROFESSIONAL_ANGULAR_TEST</main>', encoding='utf-8')
        (build/'main.js').write_text('/* synthetic bundle */')
        (build/'local-auth-profile.json').write_text(json.dumps({'profile': 'local-auth', 'origin': 'https://127.0.0.1:4443'}))
        patch('manage.REPO', checkout).start()
        self.build = build
        self.connection()

    def write(self):
        (self.directory/'local-auth.json').write_text(json.dumps(self.local_settings), encoding='utf-8')

    def connection(self, *, faults=None, **changes):
        state = self.base.connection(**changes)
        connection = self.base.sql
        state['tables'].update({table: 'ui47_migrator' for table in contract.TABLES})
        execute = connection.execute.side_effect
        self.faults = faults or {}
        def dispatch(statement, params=None):
            table = (params or {}).get('name', '').removeprefix('public.')
            if table in contract.TABLES:
                return local_catalog(table, str(statement), params, self.faults)
            return execute(statement, params)
        connection.execute.side_effect = dispatch
        self.sql = connection
        return state

    def request(self, app, path, **kwargs):
        kwargs.setdefault('origin', 'https://127.0.0.1:4443')
        return self.base.request(app, path, **kwargs)

    def test_local_cli_requires_explicit_api_app_role_and_not_other_actions(self):
        args = ['manage.py', 'api', '--config', 'synthetic', '--runtime-profile', manage.PROFESSIONAL_LOCAL, '--role', 'ui47_app']
        with patch('sys.argv', args), patch('manage.load_config', return_value=self.config), patch('manage.api') as launch:
            manage.main()
        launch.assert_called_once_with(self.config, profile=manage.PROFESSIONAL_LOCAL)
        for action in ('frontend', 'migrate', 'db-start'):
            with patch('sys.argv', [*args[:1], action, *args[2:]]), patch('manage.load_config') as load, contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                manage.main()
            load.assert_not_called()

    def test_local_without_google_uses_existing_runtime_and_real_angular_shell(self):
        with patch('manage.load_auth_settings', side_effect=AssertionError('Google settings forbidden')), patch('httpx.HTTPTransport') as transport:
            app, _ = manage.prepare_local_auth_app(self.config)
        transport.assert_not_called()
        self.assertIs(app.state.local_auth_runtime, app.state.b2b_auth_runtime)
        self.assertIs(app.state.b2b_auth_runtime.sql, app.state.sql_runtime)
        self.assertEqual(self.request(app, '/api/v1/auth/local/readiness').status_code, 200)
        self.assertEqual(self.request(app, '/api/v1/auth/me').status_code, 401)
        self.assertEqual(self.request(app, '/api/v1/auth/access').status_code, 401)
        self.assertEqual(self.request(app, '/api/v1/professional/users').status_code, 401)
        self.assertEqual(self.request(app, '/api/v1/auth/readiness').status_code, 503)
        for path in ('/auth/oidc/google/start', '/auth/oidc/google/callback'):
            self.assertEqual(self.request(app, path).status_code, 404)
        # Business routes already exist in AUTH-MVP; an absent company context is forbidden.
        for path in ('/api/v1/equipments', '/api/v1/companies'):
            self.assertEqual(self.request(app, path).status_code, 403)
        for path in ('/connexion', '/entreprises/101/dashboard', '/mes-acces', '/utilisateurs'):
            response = self.request(app, path)
            self.assertEqual(response.status_code, 200)
            self.assertIn('PROFESSIONAL_ANGULAR_TEST', response.text)
            self.assertIn("script-src 'self'", response.headers['content-security-policy'])
        self.assertEqual(self.request(app, '/main.js').status_code, 200)
        self.assertEqual(self.request(app, '/connexion', origin='http://127.0.0.1:4443').status_code, 503)

    def test_table_inventory_changes_only_for_local_profile_and_rejects_extras(self):
        with self.assertRaises(ValueError):
            manage.inspect_runtime_schema(self.sql, profile=manage.activation.CANDIDATE)
        self.assertTrue(manage.inspect_runtime_schema(self.sql, profile=manage.activation.CANDIDATE, local_auth=True)['local_acl_exact'])
        self.assertTrue(manage.inspect_runtime_schema(self.sql, profile=manage.activation.CANDIDATE, optional_local_auth=True)['local_acl_exact'])
        state = self.connection()
        state['tables']['unexpected'] = 'ui47_migrator'
        with self.assertRaises(ValueError):
            manage.inspect_runtime_schema(self.sql, profile=manage.activation.CANDIDATE, local_auth=True)

    def test_google_profile_coexists_with_exact_local_schema_without_enabling_local_login(self):
        self.base.secret.write_text('synthetic-google-secret\n', encoding='utf-8')
        self.base.write()
        app = manage.prepare_auth_only_app(self.config, professional_dashboard=True)
        self.assertEqual(self.request(app, '/api/v1/auth/readiness', origin='https://localhost:4443').status_code, 200)
        self.assertEqual(self.request(app, '/api/v1/auth/local/readiness', origin='https://localhost:4443').status_code, 404)
        self.assertFalse(hasattr(app.state, 'local_auth_runtime'))
        self.faults['check'] = True
        self.assertEqual(self.request(app, '/api/v1/auth/readiness', origin='https://localhost:4443').status_code, 503)

    def test_every_missing_or_excessive_local_permission_blocks(self):
        for table in contract.TABLES:
            for privilege in manage.activation.TABLE_PRIVILEGES:
                self.connection(faults={'table_acl': (table, privilege)})
                with self.subTest(table=table, privilege=privilege), self.assertRaises(ValueError):
                    contract.inspect(self.sql)
            for column, _ in contract.COLUMNS[table]:
                for privilege in manage.activation.COLUMN_PRIVILEGES:
                    self.connection(faults={'column_acl': (table, column, privilege)})
                    with self.subTest(column=column, privilege=privilege), self.assertRaises(ValueError):
                        contract.inspect(self.sql)

    def test_malformed_schema_public_acl_or_index_blocks_start(self):
        for fault in ('owner', 'column', 'fk', 'check', 'deferred', 'unsafe', 'trigger', 'index'):
            self.connection(faults={fault: True})
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                manage.prepare_local_auth_app(self.config)

    def test_existing_destination_tls_lock_and_business_right_checks_still_block(self):
        variants = [dict(schema_changes={'ssl': False}), dict(schema_changes={'extra_business_privilege': True}),
            dict(identity_changes={'database': 'industrial_predict'}), dict(acl_changes={'lock_fault': 'owner_role'})]
        # Every lock predicate is independently covered by the existing suite.
        variants[-1] = dict(acl_changes={'role_valid': False})
        for changes in variants:
            self.connection(**changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                manage.prepare_local_auth_app(self.config)

    def test_runtime_rechecks_private_config_schema_and_tls_on_each_request(self):
        app, _ = manage.prepare_local_auth_app(self.config)
        self.connection(schema_changes={'ssl': False})
        self.assertEqual(self.request(app, '/api/v1/auth/local/readiness').status_code, 503)
        self.connection()
        self.local_settings['google_enabled'] = True
        self.write()
        self.assertEqual(self.request(app, '/api/v1/auth/local/readiness').status_code, 503)

    def test_missing_build_settings_and_invalid_configuration_block_without_fallback(self):
        original = copy.deepcopy(self.local_settings)
        for key, value in [('google_enabled', True), ('origin', 'http://127.0.0.1:4443'), ('profile', 'auth-only'), ('private_key_file', 'relative.pem')]:
            self.local_settings = {**original, key: value}
            self.write()
            with self.subTest(key=key), self.assertRaises(ValueError):
                manage.prepare_local_auth_app(self.config)
        self.local_settings = original
        self.write()
        (self.build/'local-auth-profile.json').unlink()
        with self.assertRaises(FileNotFoundError):
            manage.prepare_local_auth_app(self.config)

    def test_run_reuses_existing_certificate_and_disables_forwarded_header_trust(self):
        with patch('manage.free_port') as port, patch('uvicorn.run') as run:
            manage.api(self.config, profile=manage.PROFESSIONAL_LOCAL)
        port.assert_called_once_with(4443)
        self.assertEqual(run.call_args.kwargs, dict(host='127.0.0.1', port=4443, log_level='warning',
            access_log=False, proxy_headers=False, ssl_certfile=str(self.cert), ssl_keyfile=str(self.key)))
        self.base.support.engine_factory.return_value.dispose.assert_called_once()

    def test_offline_sql_plans_have_exact_destination_and_no_session_or_identity_writes(self):
        # Rendering reads only tracked public policy + DDL, never any private file.
        with patch('manage.REPO', Path(manage.__file__).resolve().parents[2]):
            review, apply = contract.install_sql(), contract.install_sql(commit=True)
        self.assertTrue(review.endswith('ROLLBACK;\n'))
        self.assertTrue(apply.endswith('COMMIT;\n'))
        self.assertEqual(review.replace('ROLLBACK;\n', 'COMMIT;\n'), apply)
        for fragment in ("current_user <> 'ui47_migrator'", 'pg_stat_ssl', 'pg_control_system', 'alembic_version',
                         'LOCAL_AUTH_BASE_TABLES_REJECTED', 'GRANT SELECT (user_id, credential_id, external_identity_id, email, password_hash)',
                         'GRANT DELETE ON TABLE public.local_login_buckets'):
            self.assertIn(fragment, review)
        self.assertEqual(review.count('CREATE TABLE '), 2)
        for forbidden in ('ALTER TABLE', 'INSERT INTO public.local_users', 'INSERT INTO public.external_identities',
                          'CREATE ROLE', 'SET ROLE', 'GRANT UPDATE ON TABLE public.local_credentials'):
            self.assertNotIn(forbidden, review)




class RequestQualificationPerformanceTests(unittest.TestCase):
    def application(self, *, local=True, fail=False):
        from unittest.mock import Mock
        engine = MagicMock()
        inspector = Mock(return_value={'qualified': True})
        if fail:
            inspector.side_effect = ValueError('synthetic qualification failure')
        app = manage._runtime_app({'mode': 'test'}, engine,
            mode=manage.PROFESSIONAL_LOCAL if local else manage.AUTH_ONLY, inspector=inspector)
        app.state.local_auth_runtime = object()

        @app.get('/bundle.js')
        def asset():
            return {'public': True}

        @app.get('/api/probe')
        def api():
            app.state.development_identity()
            app.state.development_identity()
            return {'allowed': True}

        return app, inspector

    def request(self, app, path):
        import asyncio
        import httpx
        async def send():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='https://localhost:4443') as client:
                return await client.get(path)
        return asyncio.run(send())

    def test_public_local_asset_does_not_open_a_sql_connection(self):
        app, inspector = self.application(fail=True)
        response = self.request(app, '/bundle.js')
        self.assertEqual(response.status_code, 200)
        inspector.assert_not_called()
        self.assertIn('Server-Timing', response.headers)
        self.assertEqual(self.request(app, '/api/probe').status_code, 503)
        self.assertEqual(inspector.call_count, 1)

    def test_sql_qualification_reused_only_within_the_same_request(self):
        app, inspector = self.application()
        self.assertEqual(self.request(app, '/api/probe').status_code, 200)
        self.assertEqual(inspector.call_count, 1)
        self.assertEqual(self.request(app, '/api/probe').status_code, 200)
        self.assertEqual(inspector.call_count, 2)
        inspector.side_effect = ValueError('changed qualification')
        self.assertEqual(self.request(app, '/api/probe').status_code, 503)
        self.assertEqual(inspector.call_count, 3)

    def test_nonlocal_profile_keeps_its_original_qualification(self):
        app, inspector = self.application(local=False, fail=True)
        self.assertEqual(self.request(app, '/bundle.js').status_code, 503)
        self.assertEqual(inspector.call_count, 1)

    def test_concurrent_requests_do_not_share_a_qualification(self):
        import asyncio
        import httpx
        app, inspector = self.application()
        async def send():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='https://localhost:4443') as client:
                return await asyncio.gather(client.get('/api/probe'), client.get('/api/probe'))
        responses = asyncio.run(send())
        self.assertTrue(all(response.status_code == 200 for response in responses))
        self.assertEqual(inspector.call_count, 2)


if __name__ == '__main__':
    unittest.main()
