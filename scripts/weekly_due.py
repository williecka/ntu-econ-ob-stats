"""Skip delayed/redundant Friday cron runs only after a confirmed automatic success."""
from datetime import datetime, timedelta, timezone
import json
import os
import subprocess

TAIPEI = timezone(timedelta(hours=8))


def friday_start(now):
    local = now.astimezone(TAIPEI)
    friday = local - timedelta(days=(local.weekday() - 4) % 7)
    return friday.replace(hour=9, minute=17, second=0, microsecond=0)


def prior_success(runs, now):
    start = friday_start(now)
    for run in runs:
        if (run['head_branch'] == 'main' and run['event'] in ('schedule', 'push')
                and run['conclusion'] == 'success'
                and start <= datetime.fromisoformat(run['created_at'].replace('Z', '+00:00')) <= now):
            return int(run['id'])
    return None


def main():
    # GitHub-hosted runners have gh. If its read fails, still run the verified refresh.
    endpoint = (f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/"
                "weekly-refresh.yml/runs?branch=main&status=success&per_page=30")
    try:
        data = subprocess.check_output(['gh', 'api', endpoint], timeout=30)
        prior = prior_success(json.loads(data)['workflow_runs'], datetime.now(TAIPEI))
    except (OSError, subprocess.SubprocessError, KeyError, ValueError, TypeError) as exc:
        print(f'::warning::Could not verify prior run ({type(exc).__name__}). Running full checks.')
        return
    if prior:
        print('ALREADY_VERIFIED', prior)
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
            print(f'prior={prior}', file=output)


if __name__ == '__main__':
    main()
