from collections.abc import Iterator
from pathlib import Path
import socket
import threading

import httpx
import pytest
import uvicorn
from playwright.sync_api import sync_playwright

from analytics.app import create_app


@pytest.fixture
def live_service(database_url: str) -> Iterator[str]:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        server = uvicorn.Server(uvicorn.Config(create_app(database_url), log_level='error'))
        thread = threading.Thread(target=server.run, kwargs={'sockets': [sock]})
        thread.start()
        try:
            yield f'http://127.0.0.1:{sock.getsockname()[1]}'
        finally:
            server.should_exit = True
            thread.join(timeout=10)


def test_select_and_restore_empty_variant(live_service: str) -> None:
    with httpx.Client(base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'room'}).status_code == 201
        assert client.post('/controls/room/variants', json={'id': 'baseline'}).status_code == 201
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(live_service + '/reports')
        page.get_by_label('Control', exact=True).focus()
        page.keyboard.press('ArrowDown')
        page.keyboard.press('Enter')
        page.get_by_role('button', name='Select control').click()
        page.get_by_label('Evaluation variant').select_option('baseline')
        page.get_by_role('button', name='Show report').click()
        bookmark = page.url
        assert 'No evidence' in page.inner_text('main')
        page.reload()
        assert page.url == bookmark
        assert page.get_by_label('Evaluation variant').input_value() == 'baseline'
        browser.close()


def test_grid_diagnostics_colors_and_refresh(live_service: str, tmp_path: Path) -> None:
    with httpx.Client(base_url=live_service) as client:
        for control in ('room', 'other'):
            assert client.post('/controls', json={'id': control}).status_code == 201
        for kind, ids in [('variants', ['baseline', 'empty']), ('models', ['best', 'tie', 'low', 'invalid', 'unused']), ('conditions', ['day', 'night', 'unused'])]:
            for identifier in ids:
                assert client.post(f'/controls/room/{kind}', json={'id': identifier}).status_code == 201
        def submit(model: str, condition: str, values: tuple[int, int, int, int], key: str) -> None:
            fields = ['acceptable_holding_ms', 'unacceptable_holding_ms', 'acceptable_to_unacceptable_transitions', 'unacceptable_to_acceptable_transitions']
            assert client.post('/controls/room/observations', headers={'Idempotency-Key': key}, json=dict(model=model, condition=condition, variant='baseline', **dict(zip(fields, values)))).status_code == 204
        submit('best', 'day', (1, 1, 0, 1), 'a')
        submit('tie', 'day', (2, 2, 0, 2), 'b')
        submit('low', 'night', (1, 1, 1, 0), 'c')
        submit('invalid', 'day', (0, 0, 1, 0), 'd')
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(live_service + '/reports?control=room&variant=baseline')
            table = page.get_by_role('table')
            assert table.locator('thead th').all_text_contents() == ['Model', 'day', 'night']
            for model, texts, color in [('best', ['1 ⚠', '—'], 'rgb(170, 255, 0)'), ('tie', ['1 ⚠', '—'], 'rgb(170, 255, 0)'), ('low', ['—', '3 ⚠'], 'rgb(255, 84, 0)')]:
                row = table.get_by_role('row').filter(has=page.get_by_role('rowheader', name=model, exact=True))
                assert row.locator('td').all_text_contents() == texts
                assert row.locator('.rank').evaluate('(e) => getComputedStyle(e).backgroundColor') == color
            assert table.get_by_text('?', exact=True).count() == 1
            assert 'zero acceptable holding duration; zero unacceptable holding duration' in page.inner_text('main')
            assert 'invalid / day / baseline' in page.inner_text('main')
            submit('best', 'day', (0, 0, 10, 0), 'refresh')
            page.reload()
            assert table.get_by_role('row').filter(has=page.get_by_role('rowheader', name='best', exact=True)).locator('.rank').inner_text() == '2'
            page.set_viewport_size({'width': 375, 'height': 700})
            page.emulate_media(reduced_motion='reduce')
            page.get_by_role('region', name='Ranking grid').focus()
            page.keyboard.press('ArrowRight')
            assert page.get_by_role('region', name='Ranking grid').evaluate('(e) => e === document.activeElement')
            page.screenshot(path=tmp_path / 'single-variant-narrow.png', full_page=True)
            page.set_viewport_size({'width': 1440, 'height': 900})
            page.screenshot(path=tmp_path / 'single-variant-desktop.png', full_page=True)
            for query, message in [('control=other&variant=baseline', 'Unknown evaluation variant'), ('control=missing', 'Unknown control'), ('control=room&variant=empty', 'No evidence')]:
                page.goto(live_service + '/reports?' + query)
                assert message in page.inner_text('main')
            browser.close()


def test_compact_common_population(live_service: str) -> None:
    with httpx.Client(base_url=live_service) as client:
        client.post('/controls', json={'id': 'room'})
        for kind, ids in [('variants', ['a', 'b']), ('models', ['x', 'y', 'z']), ('conditions', ['day'])]:
            for identifier in ids:
                client.post(f'/controls/room/{kind}', json={'id': identifier})
        for variant, model, score in [('a', 'z', 90), ('a', 'x', 80), ('a', 'y', 60), ('b', 'x', 80), ('b', 'y', 60)]:
            assert client.post('/controls/room/observations', headers={'Idempotency-Key': variant + model}, json=dict(model=model, condition='day', variant=variant, acceptable_holding_ms=score, unacceptable_holding_ms=100-score, acceptable_to_unacceptable_transitions=1, unacceptable_to_acceptable_transitions=1)).status_code == 204
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(live_service + '/reports?control=room&mode=compare&before=a&after=b')
        assert page.get_by_role('table', name='Comparison ranks').locator('tbody tr').all_text_contents() == ['xday11=', 'yday22=']
        assert 'z / day / After b: absent' in page.inner_text('main')
        page.reload()
        assert page.get_by_label('Before', exact=True).input_value() == 'a'
        browser.close()


def test_comparison_ties_movement_and_selection_errors(live_service: str, tmp_path: Path) -> None:
    with httpx.Client(base_url=live_service) as client:
        for control in ('room', 'other'):
            assert client.post('/controls', json={'id': control}).status_code == 201
        for kind, ids in [('variants', ['a', 'b', 'empty']), ('models', ['w', 'x', 'y', 'z', 'invalid']), ('conditions', ['day'])]:
            for identifier in ids:
                assert client.post(f'/controls/room/{kind}', json={'id': identifier}).status_code == 201
        for variant, values in [('a', [90, 90, 90, 10]), ('b', [90, 50, 50, 50])]:
            for model, score in zip(['w', 'x', 'y', 'z'], values):
                assert client.post('/controls/room/observations', headers={'Idempotency-Key': variant + model}, json=dict(model=model, condition='day', variant=variant, acceptable_holding_ms=score, unacceptable_holding_ms=100-score, acceptable_to_unacceptable_transitions=1, unacceptable_to_acceptable_transitions=1)).status_code == 204
        assert client.post('/controls/room/observations', headers={'Idempotency-Key': 'invalid'}, json=dict(model='invalid', condition='day', variant='a', acceptable_holding_ms=0, unacceptable_holding_ms=1, acceptable_to_unacceptable_transitions=0, unacceptable_to_acceptable_transitions=0)).status_code == 204
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(live_service + '/reports?control=room')
        page.get_by_role('link', name='Compare variants').click()
        assert page.get_by_role('table').count() == 0
        page.get_by_label('Before', exact=True).select_option('a')
        page.get_by_label('After', exact=True).focus()
        page.keyboard.press('b')
        page.keyboard.press('Enter')
        page.get_by_role('button', name='Compare variants').click()
        table = page.get_by_role('table', name='Comparison ranks')
        assert table.locator('tbody tr').all_text_contents() == ['wday11=', 'xday12↓1', 'yday12↓1', 'zday42↑2']
        colors = table.locator('tbody tr').first.locator('.rank')
        assert colors.nth(0).evaluate('(e) => getComputedStyle(e).backgroundColor') == 'rgb(191, 255, 0)'
        assert colors.nth(1).evaluate('(e) => getComputedStyle(e).backgroundColor') == 'rgb(63, 255, 0)'
        assert 'invalid / day / Before a: zero acceptable holding duration; no user-initiated transitions' in page.inner_text('main')
        assert page.locator('details').count() == 2
        assert page.locator('details[open]').count() == 0
        page.get_by_text('Scores', exact=True).click()
        scores = page.get_by_role('table', name='Scores: compared')
        for model, change in [('w', '+0.000000'), ('x', '-40.000000'), ('z', '+40.000000')]:
            detail = scores.get_by_role('row').filter(has=page.get_by_role('rowheader', name=model, exact=True))
            assert detail.locator('td').nth(5).inner_text() == change
            compact = table.get_by_role('row').filter(has=page.get_by_role('rowheader', name=model, exact=True))
            for index in (0, 1):
                assert detail.locator('.rank').nth(index).inner_text() == compact.locator('.rank').nth(index).inner_text()
                assert detail.locator('.rank').nth(index).get_attribute('style') == compact.locator('.rank').nth(index).get_attribute('style')
        page.reload()
        assert page.get_by_label('After', exact=True).input_value() == 'b'
        for width, name in [(375, 'narrow'), (1440, 'desktop')]:
            page.set_viewport_size({'width': width, 'height': 900})
            page.get_by_role('region', name='Comparison rankings').focus()
            page.keyboard.press('ArrowRight')
            assert page.get_by_role('region', name='Comparison rankings').evaluate('(e) => e === document.activeElement')
            page.screenshot(path=tmp_path / f'comparison-{name}.png', full_page=True)
        for query, message in [
            ('control=other&mode=compare&before=a&after=b', 'Unknown evaluation variant'),
            ('control=room&mode=compare&before=a&after=unknown', 'Unknown evaluation variant'),
            ('control=room&mode=compare&before=a&after=empty', 'No common rankable population'),
            ('mode=compare&before=a', 'Select a control before an evaluation variant'),
        ]:
            page.goto(live_service + '/reports?' + query)
            assert message in page.inner_text('main')
        browser.close()


def test_comparison_boundary_warnings_and_fresh_snapshot(live_service: str) -> None:
    with httpx.Client(base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'room'}).status_code == 201
        for kind, ids in [('variants', ['a', 'b']), ('models', ['x']), ('conditions', ['day'])]:
            for identifier in ids:
                assert client.post(f'/controls/room/{kind}', json={'id': identifier}).status_code == 201
        def submit(variant: str, au: int, ua: int, key: str) -> None:
            assert client.post('/controls/room/observations', headers={'Idempotency-Key': key}, json=dict(model='x', condition='day', variant=variant, acceptable_holding_ms=1, unacceptable_holding_ms=1, acceptable_to_unacceptable_transitions=au, unacceptable_to_acceptable_transitions=ua)).status_code == 204
        submit('a', 0, 1, 'a')
        submit('b', 1, 0, 'b')
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(live_service + '/reports?control=room&mode=compare&before=a&after=b')
            assert page.get_by_role('table', name='Comparison ranks').locator('.rank').all_text_contents() == ['1 ⚠', '1 ⚠']
            for rank in page.locator('.rank').all():
                assert rank.evaluate('(e) => getComputedStyle(e).backgroundColor') == 'rgb(255, 255, 0)'
            for label in ('Before a', 'After b'):
                assert f'x / day / {label}: only one transition direction observed' in page.inner_text('main')
            submit('a', 1, 0, 'update-a')
            submit('b', 0, 1, 'update-b')
            assert page.get_by_role('table', name='Comparison ranks').locator('.rank').all_text_contents() == ['1 ⚠', '1 ⚠']
            page.reload()
            assert page.get_by_role('table', name='Comparison ranks').locator('.rank').all_text_contents() == ['1', '1']
            assert all('only one transition direction observed' not in text for text in page.locator('ul').all_text_contents())
            browser.close()


def test_details_keep_exact_snapshot_and_scroll(live_service: str, tmp_path: Path) -> None:
    model = 'model-' + 'long-identifier-' * 8
    fields = ['acceptable_holding_ms', 'unacceptable_holding_ms', 'acceptable_to_unacceptable_transitions', 'unacceptable_to_acceptable_transitions']
    with httpx.Client(base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'details'}).status_code == 201
        for kind, ids in [('variants', ['baseline']), ('models', [model, 'zero', 'invalid', 'partial', 'unused']), ('conditions', ['day'])]:
            for identifier in ids:
                assert client.post(f'/controls/details/{kind}', json={'id': identifier}).status_code == 201
        def submit(name: str, values: tuple[int, int, int, int], key: str) -> None:
            assert client.post('/controls/details/observations', headers={'Idempotency-Key': key}, json=dict(model=name, condition='day', variant='baseline', **dict(zip(fields, values)))).status_code == 204
        submit(model, (9007199254740993, 9007199254740993, 0, 9007199254740993), 'large')
        submit('zero', (1, 1, 1, 0), 'zero')
        submit('invalid', (0, 0, 1, 0), 'invalid')
        submit('partial', (0, 10, 0, 0), 'partial')
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(live_service + '/reports?control=details&variant=baseline')
            assert page.locator('details').count() == 2
            assert page.locator('details[open]').count() == 0
            requests: list[str] = []
            page.on('request', lambda request: requests.append(request.url))
            submit(model, (0, 0, 9007199254740993, 0), 'update')
            for title in ('Scores', 'Evidence'):
                page.get_by_text(title, exact=True).focus()
                page.keyboard.press('Enter')
            assert requests == []
            scores = page.get_by_role('table', name='Scores for baseline')
            evidence = page.get_by_role('table', name='Evidence for baseline')
            row = scores.get_by_role('row').filter(has=page.get_by_role('rowheader', name=model, exact=True))
            assert row.locator('td').all_text_contents() == ['day', 'baseline', '1 ⚠', '100.000000', '50.000000']
            for name in (model, 'zero'):
                grid_rank = page.get_by_role('region', name='Ranking grid').get_by_role('row').filter(has=page.get_by_role('rowheader', name=name, exact=True)).locator('.rank')
                detail_rank = scores.get_by_role('row').filter(has=page.get_by_role('rowheader', name=name, exact=True)).locator('.rank')
                assert detail_rank.inner_text() == grid_rank.inner_text()
                assert detail_rank.evaluate('(e) => getComputedStyle(e).backgroundColor') == grid_rank.evaluate('(e) => getComputedStyle(e).backgroundColor')
            assert scores.get_by_role('row').filter(has=page.get_by_role('rowheader', name='zero', exact=True)).locator('td').all_text_contents() == ['day', 'baseline', '2 ⚠', '0.000000', '50.000000']
            invalid = scores.get_by_role('row').filter(has=page.get_by_role('rowheader', name='invalid', exact=True))
            assert invalid.locator('td').all_text_contents() == ['day', 'baseline', 'N/A', 'N/A', 'N/A']
            assert invalid.locator('.rank').count() == 0
            assert scores.get_by_role('row').filter(has=page.get_by_role('rowheader', name='partial', exact=True)).locator('td').all_text_contents() == ['day', 'baseline', 'N/A', 'N/A', '0.000000']
            assert scores.get_by_role('rowheader', name='unused', exact=True).count() == 0
            assert evidence.get_by_role('rowheader', name='unused', exact=True).count() == 0
            assert evidence.get_by_role('row').filter(has=page.get_by_role('rowheader', name=model, exact=True)).locator('td').all_text_contents() == ['day', 'baseline', '9007199254740993', '9007199254740993', '0', '9007199254740993']
            assert 'invalid / day / baseline: zero acceptable holding duration; zero unacceptable holding duration' in page.locator('section > ul').inner_text()
            page.screenshot(path=tmp_path / 'details-desktop.png', full_page=True)
            page.set_viewport_size({'width': 375, 'height': 700})
            for title in ('Scores', 'Evidence'):
                region = page.get_by_role('region', name=title, exact=True)
                assert region.evaluate('(e) => e.scrollWidth > e.clientWidth')
                region.focus()
                page.keyboard.press('ArrowRight')
                page.wait_for_function('(label) => document.querySelector(`[aria-label="${label}"]`).scrollLeft > 0', arg=title)
                assert region.evaluate('(e) => e.scrollLeft > 0')
                assert region.get_by_role('rowheader', name=model, exact=True).inner_text() == model
            page.screenshot(path=tmp_path / 'details-narrow.png', full_page=True)
            page.reload()
            page.get_by_text('Scores', exact=True).click()
            assert row.locator('td').all_text_contents() == ['day', 'baseline', '1', '50.000000', '50.000000']
            browser.close()


def test_paired_evidence_snapshot_and_exclusions(live_service: str, tmp_path: Path) -> None:
    fields = ['acceptable_holding_ms', 'unacceptable_holding_ms', 'acceptable_to_unacceptable_transitions', 'unacceptable_to_acceptable_transitions']
    with httpx.Client(base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'paired'}).status_code == 201
        for kind, ids in [('variants', ['before', 'after', 'empty']), ('models', ['large', 'excluded']), ('conditions', ['day'])]:
            for identifier in ids:
                assert client.post(f'/controls/paired/{kind}', json={'id': identifier}).status_code == 201
        def submit(model: str, variant: str, values: tuple[int, int, int, int], key: str) -> None:
            assert client.post('/controls/paired/observations', headers={'Idempotency-Key': key}, json=dict(model=model, condition='day', variant=variant, **dict(zip(fields, values)))).status_code == 204
        for variant in ('before', 'after'):
            submit('large', variant, (9007199254740993, 9007199254740993, 0, 9007199254740993), variant)
        submit('excluded', 'before', (0, 10, 0, 0), 'excluded')
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(live_service + '/reports?control=paired&mode=compare&before=before&after=after')
            requests: list[str] = []
            page.on('request', lambda request: requests.append(request.url))
            submit('large', 'after', (0, 0, 9007199254740993, 0), 'update')
            for title in ('Scores', 'Evidence'):
                page.get_by_text(title, exact=True).focus()
                page.keyboard.press('Enter')
            assert requests == []
            scores = page.get_by_role('table', name='Scores: compared')
            assert scores.locator('tbody td').all_text_contents() == ['day', '1 ⚠', '1 ⚠', '100.000000', '100.000000', '+0.000000', '50.000000', '50.000000']
            evidence = page.get_by_role('table', name='Evidence: compared')
            assert evidence.locator('tbody td').all_text_contents() == ['day', '9007199254740993', '9007199254740993', '9007199254740993', '9007199254740993', '0', '0', '9007199254740993', '9007199254740993']
            for table in (scores, evidence):
                headers = table.locator('thead th').all_text_contents()[2:]
                pairs = [header for header in headers if header != 'Change (pp)']
                assert all(pairs[index].endswith(': Before before') and pairs[index+1].endswith(': After after') for index in range(0, len(pairs), 2))
            assert page.get_by_role('table', name='Scores: excluded').locator('tbody td').all_text_contents() == ['day', 'N/A', 'N/A', 'N/A', 'N/A', 'N/A', '0.000000', 'N/A']
            assert page.get_by_role('table', name='Evidence: excluded').locator('tbody td').all_text_contents() == ['day', '0', 'N/A', '10', 'N/A', '0', 'N/A', '0', 'N/A']
            for width, label in [(1440, 'desktop'), (375, 'narrow')]:
                page.set_viewport_size({'width': width, 'height': 900})
                region = page.get_by_role('region', name='Scores: compared', exact=True)
                region.focus()
                page.keyboard.press('ArrowRight')
                assert region.evaluate('(e) => e === document.activeElement')
                assert region.evaluate('(e) => e.scrollWidth > e.clientWidth')
                page.screenshot(path=tmp_path / f'paired-{label}.png', full_page=True)
            page.reload()
            page.get_by_text('Scores', exact=True).click()
            assert scores.locator('tbody td').nth(5).inner_text() == '-50.000000'
            page.goto(live_service + '/reports?control=paired&mode=compare&before=before&after=empty')
            page.get_by_text('Scores', exact=True).click()
            assert page.get_by_role('table', name='Scores: compared').count() == 0
            excluded = page.get_by_role('table', name='Scores: excluded')
            assert excluded.locator('.rank').count() == 0
            assert '100.000000' in excluded.inner_text()
            browser.close()
