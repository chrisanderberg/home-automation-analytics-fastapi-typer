"""HTTP-only loading and verification; no service/database imports."""
import csv
from http.client import HTTPException as HTTPProtocolError
import io
import json
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

import typer

from analytics.seed_fingerprint import manifest_fingerprint

from analytics.calculations import EVIDENCE_FIELDS
from analytics.demo_catalog import Definition, Scenario


class ServiceError(Exception):
    pass


class Service:
    def __init__(self, url: str) -> None:
        parsed = urlsplit(url)
        if (parsed.scheme not in ('http', 'https') or not parsed.netloc or parsed.username
                or parsed.password or parsed.query or parsed.fragment):
            raise ServiceError('Use an http(s) service URL without credentials, query or fragment')
        self.url = url.rstrip('/')

    def request(self, path: str, payload: Any = None, key: str | None = None, method: str | None = None) -> str:
        headers = {'Content-Type': 'application/json'}
        if key is not None:
            headers['Idempotency-Key'] = key
        request = Request(self.url + path, data=None if payload is None else json.dumps(payload).encode(),
                          headers=headers, method=method)
        try:
            with urlopen(request, timeout=30) as response:
                return str(response.read().decode())
        except HTTPError as error:
            # Only return service diagnostics, not the URL or request headers.
            try:
                detail = json.loads(error.read()).get('detail', 'Request failed')
            except (HTTPProtocolError, OSError):
                raise ServiceError('Service unavailable or response interrupted; rerun the same command to resume') from None
            except (ValueError, AttributeError):
                detail = 'Request failed'
            raise ServiceError(f'HTTP {error.code}: {detail}') from None
        except (URLError, TimeoutError, OSError, HTTPProtocolError):
            raise ServiceError('Service unavailable or response interrupted; rerun the same command to resume') from None

    def state(self, path: str, payload: Any = None) -> dict[str, Any]:
        result = json.loads(self.request(path, payload))
        if not isinstance(result, dict):
            raise ServiceError('Invalid service response')
        return result


def manifest_for(scenario: Scenario) -> dict[str, Any]:
    def definition(value: Definition) -> dict[str, Any]:
        return {'id': value.id, 'name': None, 'description': value.description}
    return {'scenario': scenario.name, 'version': scenario.version, 'controls': [
        {'definition': definition(control.definition),
         **{kind: [definition(item) for item in getattr(control, kind)]
            for kind in ('models', 'conditions', 'variants')},
         'submissions': [{'key': observation.key, 'payload': {
             'model': observation.model, 'condition': observation.condition, 'variant': observation.variant,
             **dict(zip(EVIDENCE_FIELDS[3:], observation.counters))}}
             for observation in control.observations]}
        for control in scenario.controls]}


def check_manifest(state: dict[str, Any], manifest: dict[str, Any]) -> None:
    fingerprint = manifest_fingerprint(manifest)
    if state.get('manifest') != manifest or state.get('fingerprint') != fingerprint:
        raise ServiceError('Scenario version or fingerprint conflict; changed content requires new versioned identities')


def run_scenario(service: Service, scenario: Scenario, output: Path, seed: bool) -> None:
    from analytics.demo import generate

    manifest = manifest_for(scenario)
    path = f'/seeds/{scenario.name}/{scenario.version}'
    state = service.state('/seeds', manifest) if seed else service.state(path)
    check_manifest(state, manifest)
    if seed and not state['complete']:
        for control in manifest['controls']:
            base = '/controls/' + control['definition']['id']
            for kind in ('models', 'conditions', 'variants'):
                existing = {item['id']: item for item in json.loads(service.request(base + '/' + kind))}
                for definition in control[kind]:
                    if definition['id'] not in existing:
                        try:
                            service.request(base + '/' + kind, definition)
                        except ServiceError as original:
                            # Another identical seed can finish this definition first.
                            try:
                                actual = json.loads(service.request(base + '/' + kind + '/' + definition['id']))
                            except (ServiceError, ValueError):
                                raise original from None
                            if actual != definition:
                                raise original from None
            for submission in control['submissions']:
                service.request(base + '/observations', submission['payload'], submission['key'])
    state = service.state(path)
    check_manifest(state, manifest)
    if not state['complete']:
        raise ServiceError('Valid partial seed; run haa-demo seed with the same selection to complete it')
    generate(output, scenario.name, False)
    directory = output / f'{scenario.name}-v{scenario.version}'
    for control in scenario.controls:
        identifier = control.definition.id
        exported = service.request(f'/controls/{identifier}/data.csv')
        generated = (directory / f'{identifier}.csv').read_text()
        # Compare identities and exact integer values, independent of row order.
        def evidence(text: str) -> dict[tuple[str, ...], tuple[int, ...]]:
            reader = csv.reader(io.StringIO(text))
            if tuple(next(reader)) != tuple(EVIDENCE_FIELDS):
                raise ServiceError('Unexpected export columns')
            result: dict[tuple[str, ...], tuple[int, ...]] = {}
            for row in reader:
                key = tuple(row[:3])
                if len(row) != 7 or key in result:
                    raise ServiceError('Invalid or duplicate exported evidence')
                result[key] = tuple(map(int, row[3:]))
            return result
        expected = {(model, condition, variant): counters
                    for model, condition, variant, counters in control.expected_evidence}
        if evidence(exported) != evidence(generated) or evidence(exported) != expected:
            raise ServiceError(f'{identifier}: exported evidence conflicts with offline evidence')
        target = directory / f'{identifier}.export.csv'
        target.write_text(exported)
        typer.echo(f'Export: {target}')
        for variant in control.variants:
            typer.echo(service.url + '/reports?' + urlencode({'control': identifier, 'variant': variant.id}))
        if len(control.variants) == 2:
            typer.echo(service.url + '/reports?' + urlencode({'control': identifier, 'mode': 'compare',
                'before': control.variants[0].id, 'after': control.variants[1].id}))
    typer.echo(f'{scenario.name} v{scenario.version}: verified')
