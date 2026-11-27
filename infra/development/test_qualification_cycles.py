"""Cycle selection regressions only. External operations are forbidden."""
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from sqlalchemy.engine import URL
import manage
import b2b_deployment as d
import b2b_qualification as q


class CycleTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / q.CONTAINER
        self.root.mkdir()
        (self.root / 'evidence').mkdir()
        self.path = self.root / 'qualification.json'
        self.raw = dict(format='b2b-isolated-qualification-v1', enabled=True,
            qualification_campaign=q.CAMPAIGN, synthetic_only=True, mode='isolated-qualification',
            runtime_profile='b2b-preparation', db_host='127.0.0.1', db_port=55443,
            database=q.DATABASE, cluster_name=q.CLUSTER, container=q.CONTAINER, volume=q.VOLUME,
            image_id=q.IMAGE, database_oid=20000, restore_database_oid=20002,
            instance_id='11111111-1111-4111-8111-111111111111',
            restore_instance_id='22222222-2222-4222-8222-222222222222',
            run_id='33333333-3333-4333-8333-333333333333', cluster_identifier='1234567890123456789',
            container_id='a'*64, volume_created_at='2026-11-15T14:49:15Z',
            ca_sha256='c'*64, server_certificate_sha256='d'*64,
            qualification_cycle='cycle-02', restore_database='b2b_deploy_restore_4h3_cycle02')
        for name in ('subprocess.run', 'subprocess.Popen', 'socket.socket.connect',
                     'psycopg.connect', 'sqlalchemy.engine.Engine.connect', 'b2b_deployment.create_engine'):
            p = patch(name, side_effect=AssertionError('External operation forbidden'))
            p.start(); self.addCleanup(p.stop)

    def qualification(self, **changes):
        return q.Qualification({**self.raw, **changes}, self.path).validate()

    def deployment(self, qualification=None):
        qual = qualification or self.qualification()
        return d.Deployment(qual.manager(manage), qual.config, qualification=qual)

    def test_two_explicit_pairs_and_historical_cycle01(self):
        for cycle, database in q.RESTORE_CYCLES.items():
            qual = self.qualification(qualification_cycle=cycle, restore_database=database)
            self.assertEqual(qual.restore_database, database)
            self.assertEqual(qual.restore_inventory()['database'], database)
            self.assertEqual(qual.restore_inventory()['database_oid'], 20002)
            self.assertEqual(qual.restore_inventory()['instance_id'], self.raw['restore_instance_id'])

    def test_missing_ambiguous_unknown_or_substituted_selection_refused(self):
        for field in ('qualification_cycle', 'restore_database'):
            raw = dict(self.raw)
            del raw[field]
            with self.subTest(missing=field), self.assertRaises(ValueError):
                q.Qualification(raw, self.path).validate()
        for changes in ({'qualification_cycle': None}, {'qualification_cycle': ['cycle-02']},
                        {'qualification_cycle': ''}, {'qualification_cycle': 'cycle-03'},
                        {'qualification_cycle': 'cycle-01'}, {'restore_database': q.RESTORE},
                        {'restore_database': q.DATABASE}, {'restore_database': 'industrial_predict_dev'},
                        {'restore_database': 'free_database'}, {'restore_database': 'b2b_deploy_restore_4h3_cycle02;DROP DATABASE x'},
                        {'restore_database': ['b2b_deploy_restore_4h3_cycle02']}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.qualification(**changes)

    def test_new_destination_precreation_guard_refuses_even_existing_empty_database(self):
        qual = self.qualification()
        qual.require_restore_absent('cycle-02', qual.restore_database, [q.DATABASE, q.RESTORE])
        with self.assertRaisesRegex(ValueError, 'already exists'):
            qual.require_restore_absent('cycle-02', qual.restore_database, [q.DATABASE, q.RESTORE, qual.restore_database])
        with self.assertRaises(ValueError):
            qual.require_restore_absent('cycle-02', qual.restore_database, qual.restore_database)

    def test_dev_destinations_ports_and_source_identity_overlap_stay_forbidden(self):
        for changes in ({'database': 'industrial_predict_dev'}, {'db_port': 5433}, {'db_port': 5434},
                        {'restore_database_oid': self.raw['database_oid']},
                        {'restore_instance_id': self.raw['instance_id']}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.qualification(**changes)

    def test_plan_hash_and_operator_confirmation_bind_cycle_name_oid_and_marker(self):
        deployment = self.deployment()
        destination = deployment.restore_inventory()
        expected = {k: destination[k] for k in ('database', 'database_oid', 'instance_id', 'cluster_identifier')}
        self.assertEqual(deployment.plan['qualification_cycle'], 'cycle-02')
        self.assertEqual(deployment.plan['restore_destination'], expected)
        self.assertEqual(deployment.plan['restore_database'], expected['database'])
        baseline = d.digest(deployment.plan)
        for changes in ({'qualification_cycle':'cycle-01', 'restore_database':q.RESTORE},
                        {'restore_database_oid':20003},
                        {'restore_instance_id':'44444444-4444-4444-8444-444444444444'}):
            self.assertNotEqual(baseline, d.digest(self.deployment(self.qualification(**changes)).plan))
        with patch.object(manage, 'b2b_confirm') as confirm, patch('sys.stdout', new=io.StringIO()) as output:
            deployment.confirm('RESTORE-ISOLATED-B2B-LOCKS', self.root/'evidence'/'cycle-02',
                               restore_destination=expected, archive_sha256='e'*64)
        bound = confirm.call_args.args[1]
        self.assertEqual(bound['plan']['restore_destination'], expected)
        self.assertEqual(bound['plan']['qualification_cycle'], 'cycle-02')
        self.assertEqual(json.loads(output.getvalue())['restore_destination'], expected)

    def test_pg_restore_uses_selected_destination_and_refuses_previous_destination(self):
        qual = self.qualification()
        manager = qual.manager(manage)
        with self.assertRaisesRegex(ValueError, 'Forbidden client database'):
            manager.b2b_pgtool(qual.config, 'pg_restore', ['--dbname='+q.RESTORE])
        archive = self.root/'evidence'/'cycle-02'/'before-b2b-locks.dump'
        with patch.object(manager, 'runtime_connect_args', return_value={'sslrootcert':str(self.root/'ca.crt')}), \
             patch.object(manager, 'db_url', return_value=URL.create('postgresql', password='synthetic')), \
             patch.object(q.shutil, 'which', return_value='synthetic-pg_restore'), \
             patch.object(q.subprocess, 'run', side_effect=[
                 subprocess.CompletedProcess([],0,b'pg_restore (PostgreSQL) 17.10',b''),
                 subprocess.CompletedProcess([],0,b'',b'')]) as run:
            manager.b2b_pgtool(qual.config, 'pg_restore', ['--dbname='+qual.restore_database, str(archive)])
        argv = run.call_args.args[0]
        self.assertIn('--dbname='+qual.restore_inventory()['database'], argv)
        self.assertIn('--host=127.0.0.1', argv)
        self.assertIn('--port=55443', argv)
        self.assertEqual(run.call_args.kwargs['env']['PGSSLMODE'], 'verify-full')

    def test_cycle02_cannot_write_or_reuse_cycle01_bundle(self):
        deployment = self.deployment()
        old = self.root/'evidence'/'cycle-01'
        old.mkdir()
        sentinel = old/'diagnostic.json'
        sentinel.write_bytes(b'unchanged prior evidence')
        with patch.object(d.policy, 'private_directory', return_value=old):
            with self.assertRaisesRegex(ValueError, 'Evidence cycle'):
                deployment.directory(old)
        self.assertEqual(sentinel.read_bytes(), b'unchanged prior evidence')
        new = self.root/'evidence'/'cycle-02'
        with patch.object(d.policy, 'private_directory', return_value=new):
            self.assertEqual(deployment.directory(new, existing=False), new)
        new.mkdir()
        (new/'restore-intent.json').write_text('{}')
        with patch.object(deployment, 'directory', return_value=new), \
             patch.object(deployment, 'backup_evidence', return_value=({}, 'hash')), \
             patch.object(deployment, 'engine') as engine, self.assertRaisesRegex(ValueError, 'No automatic repeat'):
            deployment.rehearse(new)
        engine.assert_not_called()

    def test_nonempty_restore_objects_refused_by_existing_identity_guard(self):
        deployment = self.deployment()
        for object_kind in ('table', 'relation', 'routine', 'type'):
            connection = MagicMock()
            def result(sql):
                value = MagicMock()
                value.scalars.return_value = ['public']
                value.all.return_value = [('public.unexpected','ui47_migrator')] if object_kind == 'table' else []
                scalar = 0
                if 'system_identifier::text' in sql:
                    scalar = self.raw['cluster_identifier']
                elif 'SELECT ssl ' in sql or 'pg_catalog.pg_roles' in sql:
                    scalar = True
                elif 'SELECT nspowner' in sql:
                    scalar = 'ui47_migrator'
                elif (object_kind == 'relation' and 'pg_catalog.pg_class' in sql
                      or object_kind == 'routine' and 'pg_catalog.pg_proc' in sql
                      or object_kind == 'type' and 'pg_catalog.pg_type' in sql):
                    scalar = 1
                value.scalar_one.return_value = scalar
                return value
            connection.exec_driver_sql.side_effect = result
            with self.subTest(kind=object_kind), patch.object(deployment.m, 'inspect_connection', return_value={}), \
                 self.assertRaisesRegex(ValueError, 'not empty|Residual restore'):
                deployment.identity(connection, 'migrator', deployment.restore_inventory(), empty=True)

    def test_dev_profile_plan_is_unchanged_and_approved_sources_stay_pinned(self):
        dev = q.policy.policy()
        config = {**dev['destination'], '_path':dev['profile'], '_directory':str(Path(dev['profile']).parent)}
        deployment = d.Deployment(manage, config)
        self.assertEqual(deployment.restore_database, d.RESTORE_DATABASE)
        self.assertNotIn('qualification_cycle', deployment.plan)
        self.assertFalse(deployment.plan['runtime_enabled'])
        self.assertEqual(len(d.capture()), 3)
