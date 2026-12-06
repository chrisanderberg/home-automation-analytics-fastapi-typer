import httpx
from playwright.sync_api import sync_playwright, expect

from test_web_report import live_service


def test_home_connects_reports_configuration_and_backup_status(live_service: str) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(live_service + '/')
        expect(page.get_by_role('heading', name='Home', exact=True)).to_be_visible()

        page.get_by_role('link', name='Reports', exact=True).click()
        expect(page).to_have_url(live_service + '/reports')
        page.get_by_role('link', name='Home', exact=True).click()
        expect(page).to_have_url(live_service + '/')

        page.get_by_role('link', name='Configuration', exact=True).click()
        expect(page).to_have_url(live_service + '/configuration')
        page.get_by_role('link', name='Backup status', exact=True).click()
        expect(page).to_have_url(live_service + '/backup-status')
        page.get_by_role('link', name='Configuration', exact=True).click()
        expect(page).to_have_url(live_service + '/configuration')
        page.get_by_role('link', name='Home', exact=True).click()
        expect(page).to_have_url(live_service + '/')

        page.get_by_role('link', name='Configuration', exact=True).click()
        page.get_by_role('link', name='Backup status', exact=True).click()
        page.get_by_role('link', name='Home', exact=True).click()
        expect(page).to_have_url(live_service + '/')
        browser.close()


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
        expect(page.get_by_role('definition').filter(has_text='Lighting comparison')).to_be_visible()
        with httpx.Client(trust_env=False, base_url=live_service) as client:
            assert client.get('/controls').json() == [
                {'id': 'room', 'name': 'Living room', 'description': 'Lighting comparison'}]
        browser.close()


def test_validation_copy_and_report_navigation(live_service: str) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'existing'}).status_code == 201
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(permissions=['clipboard-read', 'clipboard-write'])
        page.goto(live_service + '/configuration?control=existing')
        page.get_by_role('button', name='Copy identifier').click()
        expect(page.locator('#copy-status')).to_have_text('Identifier copied.')
        assert page.evaluate('navigator.clipboard.readText()') == 'existing'
        page.get_by_role('link', name='Reports', exact=True).click()
        expect(page.get_by_label('Control', exact=True)).to_have_value('existing')
        page.get_by_role('link', name='Configuration').click()
        expect(page).to_have_url(live_service + '/configuration?control=existing')
        expect(page.get_by_role('heading', name='existing', exact=True)).to_be_visible()
        identifier = page.locator('#create-control').get_by_label('Identifier', exact=True)
        identifier.fill('bad space')
        page.get_by_role('button', name='Create control').click()
        assert not identifier.evaluate('(e) => e.validity.valid')
        identifier.fill('existing')
        page.get_by_role('button', name='Create control').click()
        expect(page.locator('#create-error')).to_contain_text('Choose a different identifier')
        identifier.fill('empty')
        page.get_by_role('button', name='Create control').click()
        expect(page.get_by_role('heading', name='empty', exact=True)).to_be_visible()
        with httpx.Client(trust_env=False, base_url=live_service) as client:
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


def test_create_and_browse_children(live_service: str) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        client.post('/controls', json={'id': 'room'})
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(permissions=['clipboard-read', 'clipboard-write'])
        page.goto(live_service + '/configuration?control=room')
        for kind, label in [('models', 'model'), ('conditions', 'condition'),
                            ('variants', 'evaluation variant')]:
            section = page.locator('#' + kind)
            expect(section.get_by_text('No ' + kind + ' yet.')).to_be_visible()
            section.get_by_label('Identifier', exact=True).fill('shared')
            section.get_by_label('Name', exact=True).fill('Example ' + label)
            section.get_by_label('Description', exact=True).fill('No evidence needed')
            section.get_by_role('button', name='Create ' + label, exact=True).click()
            expect(section.get_by_text('Example ' + label, exact=True)).to_be_visible()
            page.evaluate("navigator.clipboard.writeText('before-copy')")
            section.get_by_role('button', name='Copy identifier').click()
            expect(section.get_by_role('status')).to_have_text('Identifier copied.')
            assert page.evaluate('navigator.clipboard.readText()') == 'shared'
            page.reload()
            expect(section.get_by_role('definition').filter(has_text='No evidence needed')).to_be_visible()
        page.get_by_role('link', name='Reports', exact=True).click()
        expect(page.get_by_label('Control', exact=True)).to_have_value('room')
        browser.close()


def test_child_validation_and_missing_control(live_service: str) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        client.post('/controls', json={'id': 'room'})
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(live_service + '/configuration?control=room')
        section = page.locator('#models')
        identifier = section.get_by_label('Identifier', exact=True)
        identifier.fill('bad space')
        section.get_by_role('button', name='Create model', exact=True).click()
        assert not identifier.evaluate('(e) => e.validity.valid')
        identifier.fill('shared')
        section.get_by_role('button', name='Create model', exact=True).click()
        expect(section.get_by_text('shared', exact=True)).to_be_visible()
        identifier.fill('shared')
        section.get_by_role('button', name='Create model', exact=True).click()
        expect(section.locator('form[data-endpoint]').get_by_role('alert')).to_contain_text('Choose a different identifier')
        with httpx.Client(trust_env=False, base_url=live_service) as client:
            assert client.delete('/controls/room/models/shared').status_code == 204
            assert client.delete('/controls/room').status_code == 204
        identifier.fill('new')
        section.get_by_role('button', name='Create model', exact=True).click()
        expect(section.locator('form[data-endpoint]').get_by_role('alert')).to_contain_text('Control no longer exists')
        page.reload()
        expect(page.get_by_text('Unknown control. Select a listed control.')).to_be_visible()
        expect(page.locator('#models')).to_have_count(0)
        browser.close()


def test_edit_and_clear_metadata(live_service: str) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        client.post('/controls', json={'id': 'room'})
        for kind in ('models', 'conditions', 'variants'):
            client.post(f'/controls/room/{kind}', json={'id': 'one'})
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(live_service + '/configuration?control=room')
        for key, path in [('control', '/controls/room')] + [
            (kind + '-one', f'/controls/room/{kind}/one')
            for kind in ('models', 'conditions', 'variants')
        ]:
            form = page.locator('#edit-' + key)
            expect(form.get_by_text('Editing seed-owned metadata can prevent verified scenario cleanup.')).to_be_visible()
            assert form.locator('[name=id], [name=control_id]').count() == 0
            for name, description in [('Updated name', 'Updated description'), ('', '')]:
                form.get_by_label('Edit name', exact=True).fill(name)
                form.get_by_label('Edit description', exact=True).fill(description)
                with page.expect_navigation():
                    form.get_by_role('button', name='Save metadata').click()
                page.reload()
                expect(form.get_by_label('Edit name', exact=True)).to_have_value(name)
                expect(form.get_by_label('Edit description', exact=True)).to_have_value(description)
                with httpx.Client(trust_env=False, base_url=live_service) as client:
                    assert client.get(path).json() == {
                        'id': path.rsplit('/', 1)[1], 'name': name or None,
                        'description': description or None}
        browser.close()


def test_edit_missing_definition_feedback(live_service: str) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'room'}).status_code == 201
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(live_service + '/configuration?control=room')
            assert client.delete('/controls/room').status_code == 204
            form = page.locator('#edit-control')
            form.get_by_label('Edit name', exact=True).fill('Updated')
            form.get_by_role('button', name='Save metadata').click()
            expect(form.get_by_role('alert')).to_have_text(
                'Definition no longer exists. Refresh configuration and select an existing definition.')
            expect(form.get_by_label('Edit name', exact=True)).to_have_value('Updated')
            browser.close()


def test_seed_metadata_warning_and_allowed_edit(live_service: str) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        assert client.post('/seeds', json={
            'scenario': 'example', 'version': 1, 'controls': [{
                'definition': {'id': 'seed-room'}, 'models': [], 'conditions': [],
                'variants': [], 'submissions': [],
            }],
        }).status_code == 200
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(live_service + '/configuration?control=seed-room')
            form = page.locator('#edit-control')
            expect(form.get_by_text(
                'Editing seed-owned metadata can prevent verified scenario cleanup.')).to_be_visible()
            form.get_by_label('Edit name', exact=True).fill('Changed seed')
            with page.expect_navigation():
                form.get_by_role('button', name='Save metadata').click()
            assert client.get('/controls/seed-room').json()['name'] == 'Changed seed'
            assert client.delete('/seeds/example/1').status_code == 409
            browser.close()


def test_delete_confirmation_and_stale_preview(live_service: str) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        client.post('/controls', json={'id': 'unused'})
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(live_service + '/configuration?control=unused')
            page.get_by_role('button', name='Delete control', exact=True).click()
            dialog = page.get_by_role('dialog')
            expect(dialog).to_contain_text('unused')
            expect(dialog).to_contain_text('models: 0')
            expect(dialog.locator('#delete-typing')).to_be_hidden()
            expect(dialog).to_contain_text('external submissions')
            dialog.get_by_role('button', name='Cancel').click()
            assert client.get('/controls/unused').status_code == 200
            page.get_by_role('button', name='Delete control', exact=True).click()
            expect(dialog.get_by_role('button', name='Confirm deletion')).to_be_enabled()
            client.post('/controls/unused/models', json={'id': 'new'})
            dialog.get_by_role('button', name='Confirm deletion').click()
            expect(dialog).to_contain_text('fresh deletion preview')
            assert client.get('/controls/unused/models/new').status_code == 200
            dialog.get_by_role('button', name='Cancel').click()
            page.get_by_role('button', name='Delete control', exact=True).click()
            expect(dialog).to_contain_text('models: 1')
            dialog.get_by_role('button', name='Confirm deletion').click()
            expect(page).to_have_url(live_service + '/configuration')
            page.locator('#identifier').fill('unused')
            page.get_by_role('button', name='Create control', exact=True).click()
            expect(page.locator('#create-error')).to_contain_text('reserved')
            browser.close()


def test_delete_children_and_protected_control(live_service: str) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        client.post('/controls', json={'id': 'room'})
        for kind in ('models', 'conditions', 'variants'):
            client.post('/controls/room/' + kind, json={'id': 'spare'})
        manifest = {'scenario': 'example', 'version': 1, 'controls': [{
            'definition': {'id': 'seeded'}, 'models': [], 'conditions': [], 'variants': [], 'submissions': []}]}
        client.post('/seeds', json=manifest)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(live_service + '/configuration?control=room')
            for kind, label in [('models', 'model'), ('conditions', 'condition'), ('variants', 'evaluation variant')]:
                page.get_by_role('button', name='Delete ' + label, exact=True).click()
                dialog = page.get_by_role('dialog')
                expect(dialog).to_contain_text('spare')
                dialog.get_by_role('button', name='Confirm deletion').click()
                expect(page.locator('#' + kind).get_by_text('No ' + kind + ' yet.')).to_be_visible()
                assert client.get('/controls/room/' + kind + '/spare').status_code == 404
            page.goto(live_service + '/configuration?control=seeded')
            page.get_by_role('button', name='Delete control', exact=True).click()
            expect(page.get_by_role('dialog')).to_contain_text('verified scenario cleanup')
            expect(page.get_by_role('button', name='Confirm deletion')).to_be_disabled()
            browser.close()


def test_evidence_deletion_requires_typed_confirmation(live_service: str) -> None:
    from test_maintenance import configure, observe
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        configure(client)
        observe(client)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(live_service + '/configuration?control=room')
            page.get_by_role('button', name='Delete control', exact=True).click()
            dialog = page.get_by_role('dialog')
            expect(dialog).to_contain_text('1 accumulated evidence records')
            expect(dialog).to_contain_text('Associated data will be deleted')
            button = dialog.get_by_role('button', name='Delete definition and data')
            expect(button).to_be_disabled()
            dialog.get_by_label('Type identifier to confirm').fill('wrong')
            expect(button).to_be_disabled()
            dialog.get_by_label('Type identifier to confirm').fill('room')
            expect(button).to_be_enabled()
            dialog.get_by_role('button', name='Cancel').click()
            assert client.get('/controls/room').status_code == 200
            page.get_by_role('button', name='Delete control', exact=True).click()
            expect(button).to_be_disabled()
            dialog.get_by_label('Type identifier to confirm').fill('room')
            client.post('/controls/room/models', json={'id': 'new'})
            button.click()
            expect(dialog).to_contain_text('fresh deletion preview')
            expect(button).to_be_disabled()
            dialog.get_by_role('button', name='Cancel').click()
            page.get_by_role('button', name='Delete control', exact=True).click()
            dialog.get_by_label('Type identifier to confirm').fill('room')
            button.click()
            expect(page).to_have_url(live_service + '/configuration')
            assert observe(client) == 404
            browser.close()


def test_description_leading_newline_survives_name_edit(live_service: str) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        client.post('/controls', json={'id': 'newline', 'description': '\nOriginal'})
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(live_service + '/configuration?control=newline')
            form = page.locator('#edit-control')
            expect(form.get_by_label('Edit description')).to_have_value('\nOriginal')
            form.get_by_label('Edit name').fill('Changed')
            with page.expect_navigation():
                form.get_by_role('button', name='Save metadata').click()
            assert client.get('/controls/newline').json()['description'] == '\nOriginal'
            browser.close()


def test_configuration_requires_javascript(live_service: str) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(java_script_enabled=False)
        page.goto(live_service + '/configuration')
        expect(page.get_by_text('JavaScript is required to save definitions and metadata.')).to_be_visible()
        expect(page.get_by_role('button', name='Create control')).to_be_disabled()
        assert page.locator('#create-control').get_attribute('method') == 'post'
        browser.close()


def test_confirmation_cannot_be_dismissed_while_pending(live_service: str) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        client.post('/controls', json={'id': 'pending'})
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            requests = []
            page.route('**/deletion-confirm', lambda route: requests.append(route))
            page.goto(live_service + '/configuration?control=pending')
            page.get_by_role('button', name='Delete control', exact=True).click()
            dialog = page.get_by_role('dialog')
            dialog.get_by_role('button', name='Confirm deletion').click()
            expect(dialog.get_by_role('button', name='Cancel')).to_be_disabled()
            page.keyboard.press('Escape')
            expect(dialog).to_be_visible()
            expect(dialog.get_by_role('button', name='Deleting…')).to_be_disabled()
            assert requests
            requests[0].fulfill(status=409, content_type='application/json',
                                body='{"detail":"Request a fresh deletion preview."}')
            expect(dialog.get_by_role('button', name='Cancel')).to_be_enabled()
            dialog.get_by_role('button', name='Cancel').click()
            expect(dialog).not_to_be_visible()
            assert client.get('/controls/pending').status_code == 200
            browser.close()


def test_cancelled_preview_cannot_replace_new_dialog(live_service: str) -> None:
    with httpx.Client(trust_env=False, base_url=live_service) as client:
        client.post('/controls', json={'id': 'stale'})
        client.post('/controls/stale/models', json={'id': 'child'})
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            requests = []
            page.route('**/controls/stale/deletion-preview', lambda route: requests.append(route))
            page.goto(live_service + '/configuration?control=stale')
            page.evaluate('''() => {
                const button = document.querySelector('[data-delete="/controls/stale"]');
                const handler = button.onclick;
                button.onclick = function(event) {
                    window.oldPreview = handler.call(this, event);
                    return window.oldPreview;
                };
            }''')
            page.get_by_role('button', name='Delete control', exact=True).click()
            dialog = page.get_by_role('dialog')
            dialog.get_by_role('button', name='Cancel').click()
            page.get_by_role('button', name='Delete model', exact=True).click()
            expect(dialog).to_contain_text('models: child')
            assert requests
            requests[0].fulfill(status=200, content_type='application/json',
                                body=client.post('/controls/stale/deletion-preview').text)
            page.evaluate('() => window.oldPreview')
            expect(dialog).to_contain_text('models: child')
            dialog.get_by_role('button', name='Confirm deletion').click()
            expect(page.get_by_text('No models yet.', exact=True)).to_be_visible()
            assert client.get('/controls/stale').status_code == 200
            browser.close()


def test_ingestion_summary_in_browser(live_service: str) -> None:
    from test_evidence import setup, submit

    with httpx.Client(trust_env=False, base_url=live_service) as client:
        setup(client)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(live_service + '/configuration?control=room')
            expect(page.get_by_text('No new evidence accepted yet.')).to_be_visible()
            assert submit(client, 'new', (17, 3, 2, 1)) == 204
            page.reload()
            expect(page.locator('#accepted-new-count')).to_have_text('1')
            receipt = page.locator('#latest-new-evidence').inner_text()
            assert 'Service acceptance' in receipt
            assert submit(client, 'new', (99, 0, 0, 0)) == 204
            page.reload()
            expect(page.locator('#duplicate-count')).to_have_text('1')
            expect(page.locator('#latest-new-evidence')).to_have_text(receipt)
            browser.close()
