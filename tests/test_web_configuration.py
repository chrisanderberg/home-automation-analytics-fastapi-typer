import httpx
from playwright.sync_api import sync_playwright, expect

from test_web_report import live_service


def test_create_and_browse_control(live_service: str) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(live_service + '/reports')
        page.get_by_role('link', name='Configuration').click()
        expect(page.get_by_text('No controls yet.')).to_be_visible()
        page.get_by_label('Identifier', exact=True).fill('room')
        page.get_by_label('Name', exact=True).fill('Living room')
        page.get_by_label('Description', exact=True).fill('Lighting comparison')
        page.get_by_role('button', name='Create control').click()
        expect(page.get_by_role('heading', name='room', exact=True)).to_be_visible()
        page.reload()
        expect(page.get_by_text('Lighting comparison', exact=True)).to_be_visible()
        with httpx.Client(base_url=live_service) as client:
            assert client.get('/controls').json() == [
                {'id': 'room', 'name': 'Living room', 'description': 'Lighting comparison'}]
        browser.close()


def test_validation_copy_and_report_navigation(live_service: str) -> None:
    with httpx.Client(base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'existing'}).status_code == 201
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(permissions=['clipboard-read', 'clipboard-write'])
        page.goto(live_service + '/configuration?control=existing')
        page.get_by_role('button', name='Copy identifier').click()
        expect(page.get_by_role('status')).to_have_text('Identifier copied.')
        assert page.evaluate('navigator.clipboard.readText()') == 'existing'
        page.get_by_role('link', name='Reports', exact=True).click()
        expect(page.get_by_label('Control', exact=True)).to_have_value('existing')
        page.get_by_role('link', name='Configuration').click()
        identifier = page.get_by_label('Identifier', exact=True)
        identifier.fill('bad space')
        page.get_by_role('button', name='Create control').click()
        assert not identifier.evaluate('(e) => e.validity.valid')
        identifier.fill('existing')
        page.get_by_role('button', name='Create control').click()
        expect(page.get_by_role('alert')).to_contain_text('Choose a different identifier')
        identifier.fill('empty')
        page.get_by_role('button', name='Create control').click()
        expect(page.get_by_role('heading', name='empty', exact=True)).to_be_visible()
        with httpx.Client(base_url=live_service) as client:
            assert client.get('/controls').json() == [
                {'id': 'empty', 'name': None, 'description': None},
                {'id': 'existing', 'name': None, 'description': None}]
        browser.close()


def test_configuration_survives_service_restart(database_url: str) -> None:
    from fastapi.testclient import TestClient
    from analytics.app import create_app

    definition = {'id': 'persisted', 'name': '<Room>', 'description': 'Definition only'}
    with TestClient(create_app(database_url)) as client:
        assert client.post('/controls', json=definition).status_code == 201
    with TestClient(create_app(database_url)) as client:
        assert client.get('/controls/persisted').json() == definition
        response = client.get('/configuration?control=persisted')
        assert response.status_code == 200
        assert '&lt;Room&gt;' in response.text
        assert 'Definition only' in response.text
        assert client.post('/controls', json=definition).status_code == 409
        assert client.post('/controls', json={'id': 'bad/id'}).status_code == 422
        assert client.get('/controls').json() == [definition]
