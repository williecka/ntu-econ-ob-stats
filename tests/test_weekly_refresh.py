"""Failure injection: no original bytes change unless the entire refresh passes."""
from pathlib import Path
import tempfile
import unittest
from scripts.weekly_refresh import prepare, RefreshError, SNAPSHOTS

ROOT = Path(__file__).resolve().parents[1]


class WeeklyRefreshTest(unittest.TestCase):
    def exercise(self, failure=None):
        scratch = ROOT / '.refresh-work'
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            root = Path(temporary)
            for name in (*SNAPSHOTS, 'raw/history.csv'):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b'original\n')
            before = {p.relative_to(root): p.read_bytes() for p in root.rglob('*') if p.is_file()}
            calls = []
            def fake(command, cwd, log):
                name = log.stem
                calls.append(name)
                stage = cwd.parent if cwd.name == 'site' else cwd
                if name == 'merge':
                    (stage / 'official.csv').write_bytes(b'new data\n')
                    (stage / 'raw/new.csv').write_bytes(b'new scorecard\n')
                if name == 'videos':
                    (stage / 'site/dist/videos.js').write_bytes(b'new videos\n')
                if failure == name:
                    raise RefreshError(f'{name}: injected failure')
                if name == 'candidate':
                    return {
                        'partial': 'CANDIDATE_ONLY 205 12 205 14 1\n',
                        'missing': 'MISSING_SCORECARD_LINK 2026017\nCANDIDATE_ONLY 205 12 205 13 0\n',
                        'empty': '',
                    }.get(failure, 'CANDIDATE_ONLY 205 12 205 14 0\n')
                if name == 'roster':
                    return '' if failure == 'roster_marker' else 'ROSTER_UNCHANGED\n'
                if name == 'videos':
                    return ('SOURCE_WARNING league feed timeout\n' if failure == 'warning' else '') + (
                        'league 50 collected 5 reachable True\njim 79 collected 8 reachable ' +
                        ('False' if failure == 'unreachable' else 'True') +
                        '\nVIDEOS_CHANGED total 129 new 1 matched 119\n')
                return ''
            if failure:
                with self.assertRaises(RefreshError):
                    prepare(root, 2026, fake)
                for relative, content in before.items():
                    self.assertEqual((root / relative).read_bytes(), content)
                self.assertFalse((root / 'raw/new.csv').exists())
                if failure in ('candidate', 'partial', 'missing', 'empty', 'merge'):
                    self.assertNotIn('roster', calls)
            else:
                changed = prepare(root, 2026, fake)
                self.assertEqual(set(changed), {'official.csv', 'raw/new.csv', 'site/dist/videos.js'})
                self.assertEqual((root / 'raw/history.csv').read_bytes(), b'original\n')
                self.assertEqual(calls, ['candidate', 'merge', 'roster', 'videos', 'aggregate', 'verify', 'verify_roster'])

    def test_failures_leave_snapshot_unchanged(self):
        for failure in ('candidate', 'partial', 'missing', 'empty', 'merge', 'roster',
                        'videos', 'warning', 'unreachable', 'roster_marker',
                        'aggregate', 'verify', 'verify_roster'):
            with self.subTest(failure=failure):
                self.exercise(failure)

    def test_success_promotes_only_allowed_changes(self):
        self.exercise()


if __name__ == '__main__':
    unittest.main()
