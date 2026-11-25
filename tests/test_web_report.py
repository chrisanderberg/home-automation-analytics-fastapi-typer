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
            page.locator('.scroll').focus()
            page.keyboard.press('ArrowRight')
            assert page.locator('.scroll').evaluate('(e) => e === document.activeElement')
            page.screenshot(path=tmp_path / 'single-variant-narrow.png', full_page=True)
            page.set_viewport_size({'width': 1440, 'height': 900})
            page.screenshot(path=tmp_path / 'single-variant-desktop.png', full_page=True)
            for query, message in [('control=other&variant=baseline', 'Unknown evaluation variant'), ('control=missing', 'Unknown control'), ('control=room&variant=empty', 'No evidence')]:
                page.goto(live_service + '/reports?' + query)
                assert message in page.inner_text('main')
            browser.close()
