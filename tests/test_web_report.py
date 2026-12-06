from collections.abc import Iterator
from pathlib import Path
from typing import Literal
import socket
import threading
import time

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
        thread = threading.Thread(target=server.run, kwargs={'sockets': [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started:
                if not thread.is_alive() or time.monotonic() >= deadline:
                    raise RuntimeError('Test HTTP server did not start')
                time.sleep(0.01)
            yield f'http://127.0.0.1:{sock.getsockname()[1]}'
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            assert not thread.is_alive(), 'Test HTTP server did not stop'


@pytest.mark.parametrize(('mode', 'fields', 'submit', 'query', 'heading'), [
    ('One variant', ('Evaluation variant',), 'Show report', 'variant=later', 'hall / later'),
    ('Compare variants', ('Before', 'After'), 'Compare variants',
     'mode=compare&before=earlier&after=later', 'hall / Before earlier / After later'),
])
def test_report_picker_submits_once_and_restores_bookmark(
    live_service: str, mode: str, fields: tuple[str, ...], submit: str, query: str, heading: str,
) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        for control, variants in [('room', ('baseline',)), ('hall', ('earlier', 'later'))]:
            assert client.post('/controls', json={'id': control}).status_code == 201
            for variant in variants:
                assert client.post(f'/controls/{control}/variants', json={'id': variant}).status_code == 201

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        reports = live_service + '/reports'
        page.goto(reports)
        assert page.get_by_role('link', name='One variant').is_visible()
        assert page.get_by_role('link', name='Compare variants').is_visible()
        if mode == 'Compare variants':
            page.get_by_role('link', name=mode).click()
        picker_url = page.url
        control_picker = page.get_by_label('Control', exact=True)
        selectors = [page.get_by_label(field, exact=True) for field in fields]
        control_picker.select_option('room')
        for selector in selectors:
            selector.select_option('baseline')
        control_picker.select_option('hall')
        assert page.url == picker_url
        for selector in selectors:
            assert selector.input_value() == ''
            assert selector.locator('option').all_text_contents() == ['Select a variant', 'earlier', 'later']
        values = ('earlier', 'later') if len(fields) == 2 else ('later',)
        for selector, value in zip(selectors, values):
            selector.select_option(value)
        page.get_by_role('button', name=submit).click()
        bookmark = reports + '?control=hall&' + query
        assert page.url == bookmark
        assert page.get_by_role('heading', name=heading, exact=True).is_visible()

        other_mode = 'One variant' if mode == 'Compare variants' else 'Compare variants'
        control_picker.select_option('room')
        page.get_by_role('link', name=other_mode).click()
        assert control_picker.input_value() == 'room'

        page.goto(bookmark)
        assert control_picker.input_value() == 'hall'
        for selector, value in zip(selectors, values):
            assert selector.input_value() == value
        assert page.get_by_role('heading', name=heading, exact=True).is_visible()
        assert page.get_by_text('No evidence for later.', exact=True).is_visible()
        browser.close()


def test_compare_picker_without_javascript(live_service: str) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'room'}).status_code == 201
        for variant in ('earlier', 'later'):
            assert client.post('/controls/room/variants', json={'id': variant}).status_code == 201

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(java_script_enabled=False)
        page.goto(live_service + '/reports')
        page.get_by_role('link', name='Compare variants').click()
        page.get_by_label('Control', exact=True).select_option('room')
        page.get_by_role('button', name='Select control').click()
        page.get_by_label('Before', exact=True).select_option('earlier')
        page.get_by_label('After', exact=True).select_option('later')
        page.get_by_role('button', name='Compare variants').click()
        assert page.get_by_role('heading', name='room / Before earlier / After later').is_visible()
        browser.close()


def test_reports_without_controls_links_to_configuration(live_service: str) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(live_service + '/reports')
        assert page.get_by_text('No controls are configured.', exact=False).is_visible()
        assert page.get_by_role('button', name='Show report').is_disabled()
        page.get_by_role('link', name='Configuration', exact=True).click()
        assert page.url == live_service + '/configuration'
        browser.close()


@pytest.mark.parametrize('java_script_enabled', [True, False])
def test_reports_links_to_configuration_for_control_without_variants(
    live_service: str, java_script_enabled: bool,
) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        for control in ('room', 'hall'):
            assert client.post('/controls', json={'id': control}).status_code == 201
        assert client.post('/controls/hall/variants', json={'id': 'baseline'}).status_code == 201

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(java_script_enabled=java_script_enabled)
        reports = live_service + '/reports'
        page.goto(reports + '?control=hall&mode=compare')
        control_picker = page.get_by_label('Control', exact=True)
        control_picker.select_option('room')
        if not java_script_enabled:
            page.get_by_role('button', name='Select control').click()
        empty_message = page.get_by_text('This control has no evaluation variants.', exact=False)
        assert empty_message.is_visible()
        assert page.get_by_role('button', name='Compare variants').is_disabled()
        page.get_by_role('link', name='Configuration', exact=True).click()
        assert page.url == live_service + '/configuration?control=room'

        page.goto(reports + '?control=room&mode=compare')
        assert empty_message.is_visible()
        control_picker.select_option('hall')
        if not java_script_enabled:
            page.get_by_role('button', name='Select control').click()
        assert not empty_message.is_visible()
        for field in ('Before', 'After'):
            page.get_by_label(field, exact=True).select_option('baseline')
        page.get_by_role('button', name='Compare variants').click()
        assert page.get_by_role('heading', name='hall / Before baseline / After baseline').is_visible()
        browser.close()


@pytest.mark.parametrize(('query', 'message', 'submit', 'heading'), [
    ('control=missing&variant=later', 'Unknown control. Select a listed control.',
     'Show report', 'room / later'),
    ('control=room&mode=compare&before=earlier&after=missing',
     'Unknown evaluation variant for this control. Select a listed evaluation variant.',
     'Compare variants', 'room / Before earlier / After later'),
])
def test_reports_recovers_from_stale_bookmarks(
    live_service: str, query: str, message: str, submit: str, heading: str,
) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'room'}).status_code == 201
        for variant in ('earlier', 'later'):
            assert client.post('/controls/room/variants', json={'id': variant}).status_code == 201

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        bookmark = live_service + '/reports?' + query
        response = page.goto(bookmark)
        assert response is not None and response.status == 404
        assert page.get_by_role('alert').inner_text() == message
        assert not page.get_by_text('No evidence', exact=False).is_visible()
        if submit == 'Show report':
            page.get_by_label('Control', exact=True).select_option('room')
            page.get_by_label('Evaluation variant', exact=True).select_option('later')
        else:
            assert page.get_by_label('Before', exact=True).input_value() == 'earlier'
            page.get_by_label('After', exact=True).select_option('later')
        assert page.url == bookmark
        page.get_by_role('button', name=submit).click()
        assert page.get_by_role('alert').count() == 0
        assert page.get_by_role('heading', name=heading, exact=True).is_visible()
        assert page.get_by_text('No evidence for later.', exact=True).is_visible()
        browser.close()


def test_grid_diagnostics_colors_and_refresh(live_service: str, tmp_path: Path) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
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
    with httpx.Client(trust_env=False, base_url=live_service) as client:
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
    with httpx.Client(trust_env=False, base_url=live_service) as client:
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
            if query == 'control=room&mode=compare&before=a&after=unknown':
                page.get_by_label('Before', exact=True).select_option('a')
                page.get_by_label('After', exact=True).select_option('b')
                page.get_by_role('button', name='Compare variants').click()
                assert page.get_by_role('table', name='Comparison ranks').is_visible()
        browser.close()


def test_comparison_boundary_warnings_and_fresh_snapshot(live_service: str) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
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
    with httpx.Client(trust_env=False, base_url=live_service) as client:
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
    with httpx.Client(trust_env=False, base_url=live_service) as client:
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


@pytest.mark.parametrize(('values', 'expected'), [
    ([4, 3, 2, 1], [(1, '63, 255, 0'), (2, '191, 255, 0'), (3, '255, 191, 0'), (4, '255, 63, 0')]),
    ([4, 4, 1, 1], [(1, '127, 255, 0')] * 2 + [(3, '255, 127, 0')] * 2),
    ([4, 4, 4, 1], [(1, '191, 255, 0')] * 3 + [(4, '255, 63, 0')]),
    ([4, 1, 1, 1], [(1, '63, 255, 0')] + [(2, '255, 191, 0')] * 3),
    ([1, 1, 1, 1], [(1, '255, 255, 0')] * 4),
    ([1], [(1, '255, 255, 0')]),
])
def test_browser_midpoint_associations(live_service: str, values: list[int], expected: list[tuple[int, str]]) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'matrix'}).status_code == 201
        for kind, identifiers in [('variants', ['a', 'b']), ('conditions', ['day']), ('models', [f'm{i}' for i in range(len(values))])]:
            for identifier in identifiers:
                assert client.post(f'/controls/matrix/{kind}', json={'id': identifier}).status_code == 201
        for variant in ('a', 'b'):
            for i, value in enumerate(values):
                assert client.post('/controls/matrix/observations', headers={'Idempotency-Key': f'{variant}{i}'}, json=dict(model=f'm{i}', condition='day', variant=variant, acceptable_holding_ms=value, unacceptable_holding_ms=1, acceptable_to_unacceptable_transitions=1, unacceptable_to_acceptable_transitions=1)).status_code == 204
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(reduced_motion='reduce')
        for query, copies in [('variant=a', 1), ('mode=compare&before=a&after=b', 2)]:
            page.goto(live_service + '/reports?control=matrix&' + query)
            page.get_by_text('Scores', exact=True).focus()
            page.keyboard.press('Enter')
            for i, (rank, color) in enumerate(expected):
                rows = page.get_by_role('row').filter(has=page.get_by_role('rowheader', name=f'm{i}', exact=True))
                cells = rows.locator('.rank')
                assert cells.all_text_contents() == [str(rank)] * (copies * 2)
                for cell in cells.all():
                    assert cell.evaluate('(e) => getComputedStyle(e).backgroundColor') == f'rgb({color})'
            for width in (375, 240):
                page.set_viewport_size({'width': width, 'height': 700})
                region = page.get_by_role('region', name='Scores: compared' if copies == 2 else 'Scores', exact=True)
                region.focus()
                page.keyboard.press('End')
                region.evaluate('(e) => { e.scrollLeft = 0; }')
                page.keyboard.press('ArrowRight')
                page.wait_for_function('(e) => e.scrollLeft > 0', arg=region.element_handle())
                assert region.evaluate('(e) => e.scrollWidth > e.clientWidth')
            assert page.evaluate('matchMedia("(prefers-reduced-motion: reduce)").matches')
        browser.close()


def test_concurrent_public_writes_preserve_report_consistency(live_service: str) -> None:
    # Variant parity distinguishes columns; a holding-duration offset makes scores change.
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'concurrent'}).status_code == 201
        for kind, identifiers in [('variants', ['a', 'b']), ('models', ['model']), ('conditions', ['day'])]:
            for identifier in identifiers:
                assert client.post(f'/controls/concurrent/{kind}', json={'id': identifier}).status_code == 201
        def submit(variant: str, key: str, amount: int = 2) -> None:
            assert client.post('/controls/concurrent/observations', headers={'Idempotency-Key': key}, json=dict(model='model', condition='day', variant=variant, acceptable_holding_ms=amount, unacceptable_holding_ms=amount + (10 if key == variant else 0), acceptable_to_unacceptable_transitions=amount, unacceptable_to_acceptable_transitions=amount)).status_code == 204
        for variant in ('a', 'b'):
            submit(variant, variant, 2 if variant == 'a' else 1)
        stop = threading.Event()
        progressed = threading.Event()
        failures: list[Exception] = []
        def write() -> None:
            try:
                index = 0
                while not stop.is_set():
                    for variant in ('a', 'b'):
                        submit(variant, f'{index}-{variant}')
                    index += 1
                    progressed.set()
            except Exception as error:
                failures.append(error)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            writer = threading.Thread(target=write)
            writer.start()
            observed: set[int] = set()
            try:
                for _ in range(12):
                    progressed.clear()
                    assert progressed.wait(timeout=10), failures
                    page.goto(live_service + '/reports?control=concurrent&mode=compare&before=a&after=b')
                    assert page.get_by_role('table', name='Comparison ranks').locator('tbody tr').all_text_contents() == ['modelday11=']
                    for title in ('Scores', 'Evidence'):
                        page.get_by_text(title, exact=True).click()
                    counters = page.get_by_role('table', name='Evidence: compared').locator('tbody td').all_text_contents()[1:]
                    a, b = int(counters[0]), int(counters[1])
                    assert counters == [str(a), str(b), str(a + 10), str(b + 10)] + [str(a), str(b)] * 2
                    from fractions import Fraction
                    left, right = Fraction(100 * a, 2 * a + 10), Fraction(100 * b, 2 * b + 10)
                    assert page.get_by_role('table', name='Scores: compared').locator('tbody td').all_text_contents() == [
                        'day', '1', '1', f'{float(left):.6f}', f'{float(right):.6f}',
                        f'{float(right - left):+.6f}', f'{float(left):.6f}', f'{float(right):.6f}']
                    assert a % 2 == 0 and b % 2 == 1
                    assert a in (b + 1, b + 3)
                    observed.add(a)
                    assert all('only one transition direction' not in text for text in page.locator('ul').all_text_contents())
                assert len(observed) > 1
            finally:
                stop.set()
                writer.join(timeout=10)
                browser.close()
            assert not writer.is_alive()
            assert not failures


def test_export_cli_browser_rounded_unequal_parity(live_service: str, tmp_path: Path) -> None:
    import os
    import subprocess

    with httpx.Client(trust_env=False, base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'precision'}).status_code == 201
        for kind, identifiers in [('variants', ['v']), ('models', ['A', 'Z']), ('conditions', ['c'])]:
            for identifier in identifiers:
                assert client.post(f'/controls/precision/{kind}', json={'id': identifier}).status_code == 201
        for model, ua in [('A', 1000000000000), ('Z', 1000000000001)]:
            assert client.post('/controls/precision/observations', headers={'Idempotency-Key': model}, json=dict(model=model, condition='c', variant='v', acceptable_holding_ms=9223372036854775807, unacceptable_holding_ms=9223372036854775807, acceptable_to_unacceptable_transitions=1000000000000, unacceptable_to_acceptable_transitions=ua)).status_code == 204
        response = client.get('/controls/precision/data.csv')
        assert response.status_code == 200
        source = tmp_path / 'evidence.csv'
        source.write_text(response.text)
    env = {key: value for key, value in os.environ.items() if key not in ('DATABASE_URL', 'TEST_DATABASE_URL')}
    env['COLUMNS'] = '240'
    cli = subprocess.run(['haa-report', 'view', str(source), 'v', '--details'], env=env, capture_output=True, text=True, check=True, timeout=30).stdout
    rows = [[cell.strip() for cell in line.split('│')[1:-1]] for line in cli.splitlines() if line.startswith('│')]
    assert ['Z', 'c', '1', '50.000000', '50.000000'] in rows
    assert ['A', 'c', '2', '50.000000', '50.000000'] in rows
    assert '9223372036854775807' in cli
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(live_service + '/reports?control=precision&variant=v')
        page.get_by_text('Scores', exact=True).click()
        page.get_by_text('Evidence', exact=True).click()
        for model, rank in [('A', '2'), ('Z', '1')]:
            row = page.get_by_role('table', name='Scores for v').get_by_role('row').filter(has=page.get_by_role('rowheader', name=model, exact=True))
            assert row.locator('td').all_text_contents() == ['c', 'v', rank, '50.000000', '50.000000']
            evidence = page.get_by_role('table', name='Evidence for v').get_by_role('row').filter(has=page.get_by_role('rowheader', name=model, exact=True))
            assert evidence.locator('td').nth(2).inner_text() == '9223372036854775807'
        browser.close()


def test_layout_values_remain_exposed_by_keyboard(live_service: str, tmp_path: Path) -> None:
    model = 'model-' + 'identifier-' * 10
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'layout'}).status_code == 201
        for kind, identifiers in [('variants', ['before', 'after']), ('models', [model, 'invalid']), ('conditions', ['day'])]:
            for identifier in identifiers:
                assert client.post(f'/controls/layout/{kind}', json={'id': identifier}).status_code == 201
        for variant in ('before', 'after'):
            for name, amount in [(model, 9007199254740993), ('invalid', 0)]:
                assert client.post('/controls/layout/observations', headers={'Idempotency-Key': variant + name}, json=dict(model=name, condition='day', variant=variant, acceptable_holding_ms=amount, unacceptable_holding_ms=amount, acceptable_to_unacceptable_transitions=0, unacceptable_to_acceptable_transitions=1)).status_code == 204
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(reduced_motion='reduce')
        for mode, query in [('single', 'variant=before'), ('compare', 'mode=compare&before=before&after=after')]:
            for width in (1440, 375, 240):
                page.set_viewport_size({'width': width, 'height': 900})
                page.goto(live_service + '/reports?control=layout&' + query)
                assert page.locator('details[open]').count() == 0
                for state in ('closed', 'open'):
                    if state == 'open':
                        for title in ('Scores', 'Evidence'):
                            page.get_by_text(title, exact=True).focus()
                            page.keyboard.press('Enter')
                        assert page.locator('details[open]').count() == 2
                        for title in ('Scores', 'Evidence'):
                            detail_label = title if mode == 'single' else title + ': compared'
                            assert page.get_by_role('region', name=detail_label, exact=True).is_visible()
                    page.screenshot(path=tmp_path / f'{mode}-{width}-{state}.png', full_page=True)
                    assert all(item.is_visible() for item in page.locator('section > ul').all())
                    assert 'zero acceptable holding duration' in page.inner_text('main')
                    for region in page.get_by_role('region').all():
                        if not region.is_visible():
                            continue
                        page.get_by_role('link').first.focus()
                        for _ in range(100):
                            page.keyboard.press('Tab')
                            if region.evaluate('(e) => e === document.activeElement'):
                                break
                        assert region.evaluate('(e) => e === document.activeElement')
                        region.evaluate('(e) => { e.scrollLeft = 0; }')
                        page.keyboard.press('ArrowRight')
                        if region.evaluate('(e) => e.scrollWidth > e.clientWidth'):
                            page.wait_for_function('(e) => e.scrollLeft > 0', arg=region.element_handle())
                        # Each complete cell must be reachable without a sticky identifier covering it.
                        rows = region.locator('tbody tr').filter(has=page.get_by_role('rowheader', name=model, exact=True))
                        label = region.get_attribute('aria-label')
                        expected_counts = {'Ranking grid': 1, 'Scores': 5, 'Evidence': 6,
                                           'Comparison rankings': 4, 'Scores: compared': 8, 'Evidence: compared': 9}
                        if label in expected_counts:
                            assert rows.count() == 1
                            assert rows.locator('td').count() == expected_counts[label]
                        else:
                            assert label in ('Scores: excluded', 'Evidence: excluded')
                            assert rows.count() == 0
                        for cell in rows.locator('td').all():
                            region.focus()
                            for _ in range(150):
                                direction = cell.evaluate("""e => {
                                    const range = document.createRange(); range.selectNodeContents(e);
                                    const r = range.getBoundingClientRect();
                                    const box = e.closest('[role=region]').getBoundingClientRect();
                                    return r.left < box.left ? 'ArrowLeft' : r.right > box.right ? 'ArrowRight' : '';
                                }""")
                                if not direction:
                                    break
                                page.keyboard.press(direction)
                                page.wait_for_timeout(20)
                            assert cell.evaluate("""e => {
                                const range = document.createRange();
                                range.selectNodeContents(e);
                                const scroller = e.closest('[role=region]');
                                const r = range.getBoundingClientRect();
                                const container = scroller.getBoundingClientRect();
                                const y = r.top + r.height / 2;
                                return r.left >= container.left && r.right <= container.right
                                    && e.contains(document.elementFromPoint(r.left + 1, y))
                                    && e.contains(document.elementFromPoint(r.right - 1, y));
                            }""")
                    page.screenshot(path=tmp_path / f'{mode}-{width}-{state}-scrolled.png', full_page=True)
                for title in ('Scores', 'Evidence'):
                    page.get_by_text(title, exact=True).focus()
                    page.keyboard.press('Space')
                assert page.locator('details[open]').count() == 0
        # Observe actual cross-document transition events, including a positive control.
        page.add_init_script("""
            window.motionEvents = [];
            addEventListener('pagereveal', event => {
                window.motionEvents.push(Boolean(event.viewTransition));
            });
        """)
        preferences: list[tuple[Literal['no-preference', 'reduce'], bool]] = [('no-preference', True), ('reduce', False)]
        for preference, expected in preferences:
            page.emulate_media(reduced_motion=preference)
            page.goto(live_service + '/reports?control=layout&variant=before')
            page.get_by_role('link', name='Compare variants', exact=True).focus()
            page.keyboard.press('Enter')
            page.wait_for_url('**/reports?**mode=compare**')
            page.wait_for_function('window.motionEvents.length > 0')
            assert page.evaluate('window.motionEvents.includes(true)') is expected
            if preference == 'reduce':
                assert page.evaluate('document.getAnimations().length') == 0
        browser.close()
