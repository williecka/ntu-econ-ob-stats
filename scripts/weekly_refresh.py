"""Prepare a weekly update in isolation; promote only after every check passes."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

SNAPSHOTS = ('official.csv', 'standings.csv', 'schedule.json',
             'site/reference/ntu-econ-roster.json', 'site/dist/data.js',
             'site/dist/videos.js', 'site/dist/index.html')


class RefreshError(RuntimeError):
    pass


def run_step(command, cwd, log):
    result = subprocess.run(command, cwd=cwd, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, encoding='utf-8',
                            errors='replace', env={**os.environ, 'PYTHONUTF8': '1'})
    log.write_text(result.stdout, encoding='utf-8')
    print(result.stdout, end='', flush=True)
    if result.returncode:
        raise RefreshError(f'{log.stem}: command failed (exit {result.returncode})')
    return result.stdout


def require_candidate(text):
    summaries = re.findall(r'^CANDIDATE_ONLY (\d+) (\d+) (\d+) (\d+) (\d+)\s*$', text, re.M)
    if len(summaries) != 1 or int(summaries[0][-1]) != 0:
        raise RefreshError('candidate: missing/invalid summary or failed scorecards')
    if re.search(r'^(MISSING_SCORECARD_LINK|SCORECARD_REVIEW)\b', text, re.M):
        raise RefreshError('candidate: incomplete scorecard coverage')


def require_sources(roster, videos):
    if not re.search(r'^ROSTER_(?:UN)?CHANGED$', roster, re.M):
        raise RefreshError('roster: missing success marker')
    if re.search(r'^SOURCE_WARNING\b', videos, re.M):
        raise RefreshError('videos: source warning; keeping the complete prior snapshot')
    for source in ('league', 'jim'):
        if not re.search(rf'^{source} .* reachable True$', videos, re.M):
            raise RefreshError(f'videos: {source} not reachable')
    if not re.search(r'^VIDEOS_(?:UN)?CHANGED total \d+ new \d+ matched \d+$', videos, re.M):
        raise RefreshError('videos: missing success marker')


def prepare(root, season, runner=run_step):
    root = Path(root).resolve()
    workspace = root / '.refresh-work'
    workspace.mkdir(exist_ok=True)
    logs = workspace / 'logs'
    logs.mkdir(exist_ok=True)
    # Nothing in the real snapshot is touched by a failed source, merge or test.
    with tempfile.TemporaryDirectory(prefix='staged-', dir=workspace) as temporary:
        stage = Path(temporary) / 'repo'
        shutil.copytree(root, stage, ignore=shutil.ignore_patterns(
            '.git', '.refresh-work', '__pycache__', 'candidate-*'))
        python = [sys.executable, '-B']
        def run(name, args, cwd=stage):
            return runner(args, cwd, logs / f'{name}.log')
        candidate = run('candidate', python + ['refresh_inputs.py', 'candidate-weekly', '--season', str(season)])
        require_candidate(candidate)
        run('merge', python + ['auto_merge_candidate.py', 'candidate-weekly'])
        roster = run('roster', python + ['refresh_roster.py'], stage / 'site')
        videos = run('videos', python + ['refresh_videos.py'], stage / 'site')
        require_sources(roster, videos)
        run('aggregate', python + ['aggregate.py', '..'], stage / 'site')
        run('verify', ['node', 'verify.cjs'], stage / 'site')
        run('verify_roster', python + ['verify_roster.py'], stage / 'site')
        old_raw = {p.name for p in (root / 'raw').glob('*.csv')}
        new_raw = {p.name for p in (stage / 'raw').glob('*.csv')}
        if not old_raw <= new_raw:
            raise RefreshError('promotion: historical scorecards disappeared')
        paths = [*SNAPSHOTS, *(f'raw/{name}' for name in sorted(new_raw))]
        # Read everything before promotion, so absent output cannot cause a partial update.
        updates = [(relative, (stage / relative).read_bytes()) for relative in paths]
        changed = []
        for relative, content in updates:
            target = root / relative
            if target.exists() and target.read_bytes() == content:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            pending = target.with_suffix(target.suffix + '.tmp')
            pending.write_bytes(content)
            pending.replace(target)
            changed.append(relative)
        return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--season', required=True, type=int)
    args = parser.parse_args()
    if not 2015 <= args.season <= 2100:
        parser.error('season must be between 2015 and 2100')
    try:
        changed = prepare(Path(__file__).resolve().parents[1], args.season)
    except Exception as exc:
        print(f'REFRESH_FAILED {exc}', file=sys.stderr)
        return 1
    print('REFRESH_VERIFIED', len(changed), ','.join(changed))
    if output := os.environ.get('GITHUB_OUTPUT'):
        with open(output, 'a', encoding='utf-8') as stream:
            stream.write('verified=true\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
