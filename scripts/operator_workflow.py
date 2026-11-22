"""Seed and verify a small operator workflow using only HTTP and CLI boundaries."""
import argparse
import re
from pathlib import Path
import subprocess
import sys

import httpx

CONTROL = 'demo-living-room'
OTHER = 'demo-bedroom'
HEADER = ('model,condition,variant,acceptable_holding_ms,unacceptable_holding_ms,'
          'acceptable_to_unacceptable_transitions,unacceptable_to_acceptable_transitions\r\n')
# Left ranks Z/X/Y; the shared population is X/Y on both sides.
OBSERVATIONS = [('Z', 'occupied', 'active-only', 1, 9),
                ('X', 'occupied', 'active-only', 1, 4),
                ('Y', 'evening', 'active-only', 2, 3),
                ('X', 'occupied', 'all-models', 1, 4),
                ('Y', 'evening', 'all-models', 2, 3)]
EXPECTED = HEADER + (
    'X,occupied,active-only,100,100,1,4\r\n'
    'X,occupied,all-models,100,100,1,4\r\n'
    'Y,evening,active-only,100,100,2,3\r\n'
    'Y,evening,all-models,100,100,2,3\r\n'
    'Z,occupied,active-only,100,100,1,9\r\n')


def payload(index: int) -> dict[str, str | int]:
    model, condition, variant, au, ua = OBSERVATIONS[index]
    return dict(model=model, condition=condition, variant=variant, acceptable_holding_ms=100,
                unacceptable_holding_ms=100, acceptable_to_unacceptable_transitions=au,
                unacceptable_to_acceptable_transitions=ua)


def seed(base_url: str, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    with httpx.Client(base_url=base_url, timeout=10) as client:
        for control in (CONTROL, OTHER):
            response = client.post('/controls', json={'id': control})
            assert response.status_code == 201, f'Use a fresh deployment: {response.text}'
            for kind, identifiers in [('models', ('X', 'Y', 'Z')), ('conditions', ('occupied', 'evening')),
                                      ('variants', ('active-only', 'all-models'))]:
                for identifier in identifiers:
                    assert client.post(f'/controls/{control}/{kind}', json={'id': identifier}).status_code == 201
        assert client.get(f'/controls/{CONTROL}/data.csv').text == HEADER
        invalid = payload(0)
        invalid['acceptable_holding_ms'] = -1
        assert client.post(f'/controls/{CONTROL}/observations', json=invalid,
                           headers={'Idempotency-Key': 'sample-0'}).status_code == 422
        assert client.get(f'/controls/{CONTROL}/data.csv').text == HEADER
        for index in range(len(OBSERVATIONS)):
            assert client.post(f'/controls/{CONTROL}/observations', json=payload(index),
                               headers={'Idempotency-Key': f'sample-{index}'}).status_code == 204
        response = client.get(f'/controls/{CONTROL}/data.csv')
        assert response.status_code == 200 and response.text == EXPECTED
        (output / 'evidence.csv').write_bytes(response.content)
        assert client.get(f'/controls/{OTHER}/data.csv').text == HEADER
    print('PASS: configuration, invalid input, exact export, and control isolation')


def reports(output: Path, verify_saved: bool = False) -> None:
    for command, arguments in [('view', ['active-only']),
                               ('compare', ['active-only', 'all-models'])]:
        for mode in ('terminal', 'details'):
            result = subprocess.run([sys.executable, '-c', 'from analytics.reporting import app; app()',
                                     command, str(output / 'evidence.csv'), *arguments,
                                     *(['--details'] if mode == 'details' else [])],
                                    check=True, capture_output=True, text=True)
            assert result.stderr == ''
            assert '┏' in result.stdout and '┓' in result.stdout
            assert '\n\n\n' not in result.stdout
            destination = output / f'{command}.{mode}'
            if verify_saved:
                assert destination.read_text() == result.stdout
            else:
                destination.write_text(result.stdout)
            if command == 'compare':
                comparison_text = re.sub(r' +[│|] +', ' | ', result.stdout)
                assert 'X | occupied | 1 | 1 | =' in comparison_text
                assert 'Y | evening | 2 | 2 | =' in comparison_text
                assert 'all-models: absent' in result.stdout
                if mode == 'details':
                    assert 'Change (pp)' in result.stdout
                    assert 'X | occupied | 80.000000 | 80.000000 | +0.000000' in re.sub(r' +[│|] +', ' | ', result.stdout)
            else:
                assert 'Global ranks' in result.stdout
                if mode == 'details':
                    for model, condition, rank in [('Z', 'occupied', '1'), ('X', 'occupied', '2'), ('Y', 'evening', '3')]:
                        cells = [[cell.strip() for cell in line.split('│')[1:-1]]
                                 for line in result.stdout.split('Details', 1)[1].splitlines()
                                 if line.startswith('│')]
                        assert any(row[:3] == [model, condition, rank] for row in cells)
            if mode == 'details':
                assert '80.000000' in result.stdout and '60.000000' in result.stdout
    print('PASS: variant grid and shared-population comparison' + (' unchanged offline' if verify_saved else ''))


def verify_restart(base_url: str, output: Path) -> None:
    with httpx.Client(base_url=base_url, timeout=10) as client:
        before = client.get(f'/controls/{CONTROL}/data.csv')
        assert before.content == (output / 'evidence.csv').read_bytes()
        for index in range(len(OBSERVATIONS)):
            assert client.post(f'/controls/{CONTROL}/observations', json=payload(index),
                               headers={'Idempotency-Key': f'sample-{index}'}).status_code == 204
        changed = payload(0)
        changed['acceptable_holding_ms'] = 101
        assert client.post(f'/controls/{CONTROL}/observations', json=changed,
                           headers={'Idempotency-Key': 'sample-0'}).status_code == 409
        assert client.get(f'/controls/{CONTROL}/data.csv').content == before.content
        assert client.get(f'/controls/{OTHER}/data.csv').text == HEADER
    print('PASS: evidence, isolation, and retry protection retained after restart')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=['seed', 'reports', 'offline', 'verify-restart'])
    parser.add_argument('--url', default='http://127.0.0.1:8000')
    parser.add_argument('--output', type=Path, default=Path('workflow-output'))
    args = parser.parse_args()
    if args.step == 'seed':
        seed(args.url, args.output)
    elif args.step == 'verify-restart':
        verify_restart(args.url, args.output)
    else:
        reports(args.output, verify_saved=args.step == 'offline')


if __name__ == '__main__':
    main()
