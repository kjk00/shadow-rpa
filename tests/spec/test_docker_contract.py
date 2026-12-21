"""ADR-0013 local checks configuration; no Docker daemon or network required."""
from __future__ import annotations

import json
import fnmatch
import re
import shlex
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HISTORICAL_LOGS = (
    's3-event-sequence-red-2026-12-04.txt',
    's3-execution-evidence-red-2026-12-04.txt',
    's3-execution-evidence-green-2026-12-04.txt',
    's3-step-event-red-2026-12-04.txt',
    's3-step-event-red-metadata-2026-12-04.txt',
    's3-step-event-green-2026-12-04.txt',
    's3-step-event-green-metadata-2026-12-04.txt',
)

def glob_regex(pattern: str) -> re.Pattern[str]:
    """Translate the plain glob/** subset used by this frozen configuration."""
    out = ''
    index = 0
    while index < len(pattern):
        char = pattern[index]
        if pattern[index:index + 3] == '**/':
            out += '(?:.*/)?'
            index += 3
        elif pattern[index:index + 2] == '**':
            out += '.*'
            index += 2
        elif char == '*':
            out += '[^/]*'
            index += 1
        elif char == '?':
            out += '[^/]'
            index += 1
        elif char == '[' and ']' in pattern[index + 1:]:
            close = pattern.index(']', index + 1)
            out += fnmatch.translate(pattern[index:close + 1])[4:-3]
            index = close + 1
        else:
            out += re.escape(char)
            index += 1
    return re.compile(out + '$')


class DockerContract(unittest.TestCase):
    def text(self, name: str) -> str:
        path = ROOT / name
        self.assertTrue(path.is_file(), f'ADR-0013 missing configuration: {name}')
        return path.read_text(encoding='utf-8')

    def instructions(self):
        logical = re.sub(r'\\\n[ \t]*', ' ', self.text('Dockerfile'))
        result = []
        for line in logical.splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            kind, separator, value = line.partition(' ')
            self.assertTrue(separator, 'Dockerfile instruction requires an argument')
            result.append((kind.upper(), value.strip()))
        return result

    def service(self):
        document = json.loads(self.text('compose.yaml'))
        self.assertIsInstance(document, dict)
        self.assertEqual(set(document), {'services'})
        self.assertEqual(set(document['services']), {'checks'})
        service = document['services']['checks']
        self.assertIsInstance(service, dict)
        return service

    def rules(self):
        rules = []
        for line in self.text('.dockerignore').splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            include = line.startswith('!')
            pattern = line[1:] if include else line
            self.assertNotIn('\\', pattern, 'unsupported ignore escape syntax')
            rules.append((include, pattern.strip('/')))
        self.assertTrue(rules)
        self.assertEqual(rules[0], (False, '**'), 'build context must start default-deny')
        return rules

    def included(self, path: str) -> bool:
        components = path.split('/')
        candidates = ['/'.join(components[:index]) for index in range(1, len(components) + 1)]
        included = True
        for include, pattern in self.rules():
            regex = glob_regex(pattern)
            if any(regex.fullmatch(candidate) for candidate in candidates):
                included = include
        return included

    def test_compose_has_only_one_local_build(self):
        service = self.service()
        self.assertEqual(service['build'], {'context': '.', 'dockerfile': 'Dockerfile'})
        self.assertIn(service.get('restart', 'no'), ('no',))
        self.assertNotIn('command', service, 'Compose must use tested image CMD')
        self.assertNotIn('entrypoint', service)

    def test_compose_enforces_offline_readonly_nonroot_checks(self):
        service = self.service()
        self.assertEqual(service['network_mode'], 'none')
        self.assertIs(service['read_only'], True)
        self.assertEqual(service['user'], '10001:10001')
        self.assertEqual(service['cap_drop'], ['ALL'])
        self.assertEqual(service['security_opt'], ['no-new-privileges:true'])
        self.assertEqual(service['tmpfs'], ['/tmp'])

    def test_compose_disallows_hosts_mounts_secrets_ports_or_extra_privileges(self):
        service = self.service()
        self.assertLessEqual(set(service), {
            'build', 'restart', 'network_mode', 'read_only', 'user',
            'cap_drop', 'security_opt', 'tmpfs',
        })

    def test_python_base_and_poetry_bootstrap_are_version_pinned(self):
        instructions = self.instructions()
        bases = [value for kind, value in instructions if kind == 'FROM']
        self.assertTrue(bases)
        stages = set()
        for value in bases:
            words = shlex.split(value)
            self.assertIn(len(words), (1, 3))
            self.assertIn(words[0], {'python:3.12.15-slim-bookworm'} | stages)
            if len(words) == 3:
                self.assertEqual(words[1].upper(), 'AS')
                self.assertRegex(words[2], r'^[A-Za-z][A-Za-z0-9_-]*$')
                self.assertNotIn(words[2], stages)
                stages.add(words[2])
        runs = '\n'.join(value for kind, value in instructions if kind == 'RUN')
        self.assertRegex(runs, r'poetry==2\.5\.1(?:[ \t\"\']|$)')
        self.assertNotRegex(runs, r'(?i)(apt(?:-get)?\s|playwright|chromium|pyside|qtbase)')

    def test_project_dependencies_follow_existing_lock_check(self):
        instructions = self.instructions()
        all_text = '\n'.join(f'{kind} {value}' for kind, value in instructions)
        self.assertNotRegex(all_text, r'poetry\s+(?:lock|update)(?:\s|$)')
        check = re.search(r'poetry\s+check\s+--lock', all_text)
        install = re.search(r'poetry\s+(?:install|sync)(?:\s|$)', all_text)
        self.assertIsNotNone(check, 'must check lock consistency before installation')
        self.assertIsNotNone(install, 'must install project using Poetry lock')
        self.assertLess(check.start(), install.start())
        self.assertNotIn('PYTHONPATH', all_text)

    def test_copy_sources_are_explicit_allowlisted_and_root_owned(self):
        permitted = {
            'pyproject.toml', 'poetry.lock', 'src', 'tests', 'tools', 'docs',
            'README.md', 'CONTRIBUTING.md', 'AGENTS.md', '.gitignore',
            'Dockerfile', '.dockerignore', 'compose.yaml',
        }
        copied = set()
        stages = set()
        current_stage = None
        for kind, value in self.instructions():
            self.assertNotEqual(kind, 'ADD', 'remote or implicit extraction ADD is forbidden')
            if kind == 'FROM':
                if current_stage is not None:
                    stages.add(current_stage)
                words = shlex.split(value)
                current_stage = words[2] if len(words) == 3 and words[1].upper() == 'AS' else None
            if kind != 'COPY':
                continue
            words = json.loads(value) if value.startswith('[') else shlex.split(value)
            self.assertGreaterEqual(len(words), 2)
            if words[0].startswith('--from='):
                self.assertIn(words[0].partition('=')[2], stages, 'only earlier named stages may supply artifacts')
                self.assertGreaterEqual(len(words), 3)
                self.assertFalse(any(word.startswith('--') for word in words[1:]))
                self.assertTrue(all(word.startswith('/opt/') and '..' not in Path(word).parts for word in words[1:]))
                continue
            self.assertFalse(any(word.startswith('--') for word in words), 'COPY must retain root ownership')
            for source in words[:-1]:
                source = source.rstrip('/')
                self.assertIn(source, permitted, 'COPY may only use explicit approved paths')
                copied.add(source)
        self.assertGreaterEqual(copied, {'pyproject.toml', 'poetry.lock', 'src', 'tests', 'tools', 'docs'})

    def test_venv_is_outside_scanned_worktree_and_final_user_is_nonroot(self):
        instructions = self.instructions()
        self.assertEqual([v for k, v in instructions if k == 'WORKDIR'][-1], '/workspace')
        self.assertEqual([v for k, v in instructions if k == 'USER'][-1], '10001:10001')
        environment = '\n'.join(v for k, v in instructions if k == 'ENV')
        self.assertIn('/opt/venv', environment)
        self.assertNotIn('/workspace/.venv', environment)
        self.assertRegex(environment, r'PYTHONDONTWRITEBYTECODE[= ]+[\"]?1')
        self.assertRegex(environment, r'PATH[= ]+[\"]?/opt/venv/bin:')
        runs = '\n'.join(v for k, v in instructions if k == 'RUN')
        self.assertNotRegex(runs, r'chown[^\n]*(?:/workspace|\s\.\s|\s\.$)')

    def test_default_command_is_exact_order_and_shell_fail_fast(self):
        commands = [v for k, v in self.instructions() if k == 'CMD']
        self.assertEqual(len(commands), 1)
        command = json.loads(commands[0])
        self.assertIsInstance(command, list)
        self.assertEqual(len(command), 3)
        self.assertIn(command[0], ('sh', '/bin/sh'))
        self.assertEqual(command[1], '-c')
        lexer = shlex.shlex(command[2], posix=True, punctuation_chars=';&|')
        lexer.whitespace_split = True
        self.assertEqual(list(lexer), [
            'python', '-m', 'unittest', 'discover', '-s', 'tests/unit', '&&',
            'python', '-m', 'unittest', 'discover', '-s', 'tests/spec', '&&',
            'python', 'tools/check_m0.py',
        ])
        self.assertFalse(any(k == 'ENTRYPOINT' for k, _ in self.instructions()))

    def test_ignore_admits_source_contracts_and_required_root_documents(self):
        self.rules()
        for path in (
            'Dockerfile', '.dockerignore', 'compose.yaml', 'pyproject.toml', 'poetry.lock',
            'README.md', 'AGENTS.md', 'CONTRIBUTING.md',
            'src/shadow_rpa/execution/step_event.py', 'src/shadow_rpa/workflow/workflow.schema.json',
            'tests/spec/test_docker_contract.py', 'tools/check_m0.py',
            'docs/adr/0013-docker-development-checks.md', 'docs/contracts/openapi.json',
            'docs/test-fixtures/s3-step-event-v1.json', 'docs/traceability.csv',
        ):
            with self.subTest(path=path):
                self.assertTrue(self.included(path), 'required input excluded from context')

    def test_ignore_admits_only_reviewed_evidence_files(self):
        self.rules()
        reviewed = HISTORICAL_LOGS + (
            's3-synthetic-row-shared-budget-successor-protected-inputs-v9-2026-12-16.json',
            's3-synthetic-row-shared-handoff-successor-protected-inputs-v9-2026-12-16.json',
            'cli-result-boundary-docker-run-2026-12-17.txt',
            'cli-result-boundary-docker-run-2026-12-17.metadata.json',

            'cli-result-boundary-testing-red-2026-12-16.txt',
            'cli-result-boundary-testing-red-2026-12-16.metadata.json',
            'cli-result-boundary-testing-red-final-2026-12-16.txt',
            'cli-result-boundary-testing-red-final-2026-12-16.metadata.json',
            'cli-result-boundary-testing-green-initial-target-2026-12-16.txt',
            'cli-result-boundary-testing-green-initial-target-2026-12-16.metadata.json',
            'cli-result-boundary-testing-green-initial-unit-2026-12-16.txt',
            'cli-result-boundary-testing-green-initial-unit-2026-12-16.metadata.json',
            'cli-result-boundary-testing-green-initial-spec-2026-12-16.txt',
            'cli-result-boundary-testing-green-initial-spec-2026-12-16.metadata.json',
            'cli-result-boundary-testing-green-initial-m0-2026-12-16.txt',
            'cli-result-boundary-testing-green-initial-m0-2026-12-16.metadata.json',
            'cli-result-boundary-testing-green-final-spec-2026-12-16.txt',
            'cli-result-boundary-testing-green-final-spec-2026-12-16.metadata.json',
            'cli-result-boundary-testing-green-final-m0-2026-12-16.txt',
            'cli-result-boundary-testing-green-final-m0-2026-12-16.metadata.json',
            'cli-result-boundary-integration-guard-maintenance-2026-12-16.json',
            's3-synthetic-row-shared-budget-successor-protected-inputs-v10-2026-12-16.json',
            's3-synthetic-row-shared-handoff-successor-protected-inputs-v10-2026-12-16.json',
            's3-synthetic-row-shared-budget-successor-protected-inputs-v11-2026-12-18.json',
            's3-synthetic-row-shared-handoff-successor-protected-inputs-v11-2026-12-18.json',
            's3-synthetic-row-shared-budget-successor-protected-inputs-v12-2026-12-18.json',
            's3-synthetic-row-shared-handoff-successor-protected-inputs-v12-2026-12-18.json',
            's3-synthetic-row-shared-budget-successor-protected-inputs-v14-2026-12-18.json',
            's3-synthetic-row-shared-handoff-successor-protected-inputs-v14-2026-12-18.json',
            's3-synthetic-row-shared-budget-successor-protected-inputs-v15-2026-12-18.json',
            's3-synthetic-row-shared-handoff-successor-protected-inputs-v15-2026-12-18.json',
            's3-synthetic-row-shared-budget-successor-protected-inputs-v16-2026-12-19.json',
            's3-synthetic-row-shared-handoff-successor-protected-inputs-v16-2026-12-19.json',
            's3-synthetic-row-shared-budget-successor-protected-inputs-v17-2026-12-19.json',
            's3-synthetic-row-shared-handoff-successor-protected-inputs-v17-2026-12-19.json',
            's3-synthetic-row-shared-budget-successor-protected-inputs-v18-2026-12-19.json',
            's3-synthetic-row-shared-handoff-successor-protected-inputs-v18-2026-12-19.json',
        )
        for name in reviewed:
            with self.subTest(name=name):
                self.assertTrue(self.included('docs/test-reports/evidence/' + name))
        for name in ('docker-checks-red-2026-12-04.txt', 'unreviewed.txt', 's3-step-event-secret.txt'):
            with self.subTest(name=name):
                self.assertFalse(self.included('docs/test-reports/evidence/' + name))

    def test_ignore_default_denies_unknown_root_and_sensitive_paths(self):
        self.rules()
        relative = (
            '.legacy/pre-rebuild/recovery.txt', '.git/config', '.aws/credentials',
            '.codex/config.toml', '.agents/settings.json', '.env', '.env.production',
            'secrets/password.txt', 'runtime/state.json', 'data/orders.json',
            'artifacts/session.json', '.venv/lib/site.py', 'venv/lib/site.py',
            'build/output.txt', 'dist/app.whl',
        )
        for path in ('unknown-root.txt', 'unknown/new.txt'):
            with self.subTest(path=path):
                self.assertFalse(self.included(path), 'unknown root input must remain excluded')
        for prefix in ('', 'src/', 'tests/', 'tools/', 'docs/', 'docs/deep/'):
            for path in relative:
                with self.subTest(path=prefix + path):
                    self.assertFalse(self.included(prefix + path))

    def test_ignore_excludes_nested_secret_files_caches_and_build_outputs(self):
        self.rules()
        relative = (
            'auth.key', 'auth.pem', 'auth.p12', 'auth.pfx', 'records.db',
            'session.sqlite', 'session.sqlite3', 'trace.log', '.DS_Store',
            '__pycache__/cache.pyc', '.pytest_cache/cache', '.mypy_cache/cache',
            '.ruff_cache/cache', '.coverage', 'htmlcov/index.html',
            'playwright-report/index.html', 'test-results/report.txt',
            'package.egg-info/PKG-INFO',
        )
        for prefix in ('src/', 'tests/', 'tools/', 'docs/deep/'):
            for path in relative:
                with self.subTest(path=prefix + path):
                    self.assertFalse(self.included(prefix + path))


if __name__ == '__main__':
    unittest.main()
