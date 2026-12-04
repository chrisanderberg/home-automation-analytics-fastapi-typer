"""Verify the installed catalog workflow on a disposable service deployment."""
import argparse
from pathlib import Path
import shlex
import subprocess

import httpx


def demo(*arguments: str) -> str:
    result = subprocess.run(['haa-demo', *arguments], check=True, capture_output=True, text=True)
    print(result.stdout, end='')
    return result.stdout


def check_links(transcript: str) -> None:
    with httpx.Client(timeout=10) as client:
        links = [line for line in transcript.splitlines() if line.startswith('http')]
        assert links, 'No report links emitted'
        for link in links:
            response = client.get(link)
            assert response.status_code == 200, link
        assert 'overview' in transcript


def seed(base_url: str, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    generated = demo('generate', '--all', '--output', str(output / 'catalog'))
    (output / 'commands.txt').write_text(generated)
    with httpx.Client(base_url=base_url) as client:
        assert client.get('/controls').json() == [], 'Requires a disposable empty deployment'
        assert client.post('/controls', json={'id': 'unrelated-control'}).status_code == 201
    check_links(demo('seed', '--url', base_url, '--all', '--output', str(output / 'catalog')))
    check_links(demo('seed', '--url', base_url, '--all', '--output', str(output / 'catalog')))


def reports(output: Path, verify_saved: bool = False) -> None:
    commands = [shlex.split(line) for line in (output / 'commands.txt').read_text().splitlines()
                if line.startswith('haa-report ')]
    assert commands
    for index, command in enumerate(commands):
        for details in (False, True):
            arguments = command if details else [arg for arg in command if arg != '--details']
            result = subprocess.run(arguments, check=True, capture_output=True, text=True)
            destination = output / f'report-{index}-{details}.txt'
            if verify_saved:
                assert destination.read_text() == result.stdout
            else:
                destination.write_text(result.stdout)
    print('PASS: all catalog terminal reports' + (' unchanged offline' if verify_saved else ''))


def verify_restart(base_url: str, output: Path) -> None:
    # Verify before reseeding so startup mutations cannot be hidden by a retry.
    check_links(demo('verify', '--url', base_url, '--all', '--output', str(output / 'restored')))
    demo('clean', '--url', base_url, '--scenario', 'overview')
    demo('seed', '--url', base_url, '--scenario', 'overview', '--output', str(output / 'restored'))
    demo('clean', '--url', base_url, '--all')
    with httpx.Client(base_url=base_url) as client:
        controls = client.get('/controls').json()
        assert len(controls) == 1 and controls[0]['id'] == 'unrelated-control'
    check_links(demo('seed', '--url', base_url, '--all', '--output', str(output / 'restored')))
    print('PASS: persisted ownership, selected/all cleanup, unrelated control preservation, reseeding')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=['seed', 'reports', 'offline', 'verify-restart'])
    parser.add_argument('--url')
    parser.add_argument('--output', type=Path, default=Path('workflow-output'))
    args = parser.parse_args()
    if args.step in ('seed', 'verify-restart') and not args.url:
        parser.error('--url is required for seed and verify-restart')
    if args.step == 'seed':
        seed(args.url, args.output)
    elif args.step == 'verify-restart':
        verify_restart(args.url, args.output)
    else:
        reports(args.output, verify_saved=args.step == 'offline')


if __name__ == '__main__':
    main()
