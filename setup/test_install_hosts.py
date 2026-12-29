from pathlib import Path
import json
import subprocess
import tempfile
import unittest

import install_hosts as setup


class FakeHost:
    def __init__(self, host, repo):
        self.host = host
        self.repo = repo
        self.market = None
        self.plugin = None
        self.calls = []
        self.fail = None

    def run(self, argv):
        args = argv[1:]
        self.calls.append(args)
        if self.fail == args:
            return subprocess.CompletedProcess(argv, 1, '', 'private host error')
        if args == ['plugin', 'marketplace', 'list', '--json']:
            rows = [self.market] if self.market else []
            result = rows if self.host == 'claude-code' else {'marketplaces': rows}
        elif args[:3] == ['plugin', 'list', '--json']:
            rows = [self.plugin] if self.plugin else []
            result = rows if self.host == 'claude-code' else {'installed': rows}
        elif args[:3] == ['plugin', 'marketplace', 'add']:
            self.market = {'name': setup.MARKETPLACE, 'source': {'path': args[3]}}
            result = {}
        elif args[:2] in (['plugin', 'add'], ['plugin', 'install'], ['plugin', 'update']):
            self.plugin = {'id': setup.PLUGIN_ID, 'version': setup.version_from_repo(self.repo), 'enabled': True, 'scope': 'user'}
            result = {}
        elif args[:2] == ['plugin', 'enable']:
            self.plugin['enabled'] = True
            result = {}
        elif args[:3] in (['plugin', 'marketplace', 'upgrade'], ['plugin', 'marketplace', 'update']):
            result = {}
        else:
            raise AssertionError(f'unexpected host command {args}')
        return subprocess.CompletedProcess(argv, 0, json.dumps(result), '')

    def mutations(self):
        return [call for call in self.calls if 'list' not in call]


class HostAdapterTests(unittest.TestCase):
    def setUp(self):
        self.repo = setup.REPO
        self.which = lambda name: f'/fake/{name}'
        self.version = setup.version_from_repo(self.repo)

    def test_plan_and_unapproved_install_are_read_only(self):
        for host in ('codex', 'claude-code'):
            with self.subTest(host=host):
                fake = FakeHost(host, self.repo)
                self.assertEqual(setup.inspect_cli_host(host, self.repo, fake.run, self.which)['status'], 'ready_to_install')
                self.assertEqual(setup.install_cli_host(host, self.repo, False, fake.run, self.which)['status'], 'approval_required')
                self.assertEqual(fake.mutations(), [])

    def test_missing_cli(self):
        fake = FakeHost('codex', self.repo)
        result = setup.install_cli_host('codex', self.repo, True, fake.run, lambda _: None)
        self.assertEqual(result['status'], 'cli_missing')
        self.assertEqual(fake.calls, [])

    def test_exact_source_registration_install_and_idempotence(self):
        for host in ('codex', 'claude-code'):
            with self.subTest(host=host), tempfile.TemporaryDirectory() as directory:
                fake = FakeHost(host, self.repo)
                kwargs = {'runner': fake.run, 'which': self.which, 'home': Path(directory)}
                result = setup.install_cli_host(host, self.repo, True, **kwargs)
                self.assertEqual(result['status'], 'installed_verified')
                self.assertEqual(result['installed_version'], self.version)
                self.assertTrue(result['enabled'])
                self.assertEqual(len(fake.mutations()), 2)
                self.assertEqual(setup.install_cli_host(host, self.repo, True, **kwargs)['status'], 'already_installed')
                self.assertEqual(len(fake.mutations()), 2)

    def test_unrelated_marketplace_and_duplicate_install_block(self):
        fake = FakeHost('codex', self.repo)
        fake.market = {'name': setup.MARKETPLACE, 'source': 'https://github.com/other/other'}
        self.assertEqual(setup.install_cli_host('codex', self.repo, True, fake.run, self.which)['status'], 'blocked_marketplace_conflict')
        self.assertEqual(fake.mutations(), [])
        with self.assertRaises(setup.HostSetupError):
            setup.exact_plugin([{'id': setup.PLUGIN_ID}, {'pluginId': setup.PLUGIN_ID}])

    def test_failed_install_does_not_report_completion_or_leak_error(self):
        fake = FakeHost('codex', self.repo)
        fake.fail = ['plugin', 'add', setup.PLUGIN_ID]
        result = setup.install_cli_host('codex', self.repo, True, fake.run, self.which)
        self.assertEqual(result['status'], 'blocked_host_install')
        self.assertNotIn('private host error', str(result))

    def test_source_recognition_is_exact(self):
        self.assertTrue(setup.marketplace_source_matches({'marketplaceSource': {'source': 'https://github.com/' + setup.OFFICIAL_REPO + '.git'}}, self.repo))
        self.assertFalse(setup.marketplace_source_matches({'source': 'https://github.com/' + setup.OFFICIAL_REPO + '-other'}, self.repo))

    def test_existing_non_user_scope_is_preserved(self):
        fake = FakeHost('claude-code', self.repo)
        fake.market = {'name': setup.MARKETPLACE, 'source': {'path': str(self.repo)}}
        fake.plugin = {'id': setup.PLUGIN_ID, 'version': self.version, 'enabled': True, 'scope': 'project'}
        result = setup.install_cli_host('claude-code', self.repo, True, fake.run, self.which)
        self.assertEqual(result['status'], 'blocked_existing_non_user_scope')
        self.assertEqual(fake.mutations(), [])

    def test_disabled_claude_only_enables_after_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            fake = FakeHost('claude-code', self.repo)
            fake.market = {'name': setup.MARKETPLACE, 'source': {'path': str(self.repo)}}
            fake.plugin = {'id': setup.PLUGIN_ID, 'version': self.version, 'enabled': False, 'scope': 'user'}
            kwargs = {'runner': fake.run, 'which': self.which, 'home': Path(directory)}
            self.assertEqual(setup.inspect_cli_host('claude-code', self.repo, fake.run, self.which)['status'], 'needs_enable')
            self.assertEqual(setup.install_cli_host('claude-code', self.repo, False, **kwargs)['status'], 'approval_required')
            self.assertEqual(fake.mutations(), [])
            self.assertEqual(setup.install_cli_host('claude-code', self.repo, True, **kwargs)['status'], 'installed_verified')
            self.assertEqual(fake.mutations(), [['plugin', 'enable', setup.PLUGIN_ID, '--scope', 'user']])

    def test_existing_local_codex_market_does_not_use_git_refresh(self):
        fake = FakeHost('codex', self.repo)
        fake.market = {'name': setup.MARKETPLACE, 'marketplaceSource': {'sourceType': 'local', 'source': str(self.repo)}}
        fake.plugin = {'id': setup.PLUGIN_ID, 'version': '1.1.0', 'enabled': True}
        self.assertEqual(setup.install_cli_host('codex', self.repo, True, fake.run, self.which)['status'], 'installed_verified')
        self.assertEqual(fake.mutations(), [['plugin', 'add', setup.PLUGIN_ID]])

    def test_host_reported_source_bytes_are_checked(self):
        actual = self.repo / 'plugins' / setup.PLUGIN
        for host, plugin in [('codex', {'source': {'path': str(actual)}}), ('claude-code', {'readFromFolder': str(actual)})]:
            with self.subTest(host=host):
                self.assertEqual(setup.plugin_source_readback(host, plugin, self.repo)['source_readback'], 'matched')
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(setup.plugin_source_readback('codex', {'source': {'path': directory}}, self.repo)['source_readback'], 'unavailable')

    def test_standalone_link_preserves_recipient_files(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            source = home / '.agents/skills' / setup.PLUGIN
            source.mkdir(parents=True)
            (source / 'SKILL.md').write_bytes((self.repo / 'SKILL.md').read_bytes())
            self.assertEqual(setup.link_claude_skill(home, self.repo)['status'], 'linked')
            self.assertEqual(setup.link_claude_skill(home, self.repo)['status'], 'already_linked')
            target = home / '.claude/skills' / setup.PLUGIN
            target.unlink()
            target.mkdir()
            (target / 'SKILL.md').write_text('recipient custom skill')
            self.assertEqual(setup.link_claude_skill(home, self.repo)['status'], 'blocked_existing_skill')
            self.assertEqual((target / 'SKILL.md').read_text(), 'recipient custom skill')


if __name__ == '__main__':
    unittest.main()
