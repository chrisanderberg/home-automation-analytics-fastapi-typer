"""Browse persisted control definitions."""
from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from analytics.definitions import Definition


def configuration_router(list_controls: Callable[[], list[Definition]],
                         list_children: Callable[[str, str], list[Definition]],
                         ingestion_status: Callable[[str], dict[str, object]]) -> APIRouter:
    router = APIRouter()
    templates = Jinja2Templates(directory=str(Path(__file__).parent / 'templates'))

    @router.get('/configuration', response_class=HTMLResponse)
    def configuration(request: Request, control: str = '') -> HTMLResponse:
        controls = list_controls()
        selected = next((item for item in controls if item.id == control), None)
        return templates.TemplateResponse(request=request, name='configuration.html', context={
            'controls': controls, 'selected': selected,
            'ingestion': ingestion_status(selected.id) if selected else None,
            'collections': [
                {'kind': kind, 'label': label, 'items': list_children(kind, selected.id)}
                for kind, label in [('models', 'model'), ('conditions', 'condition'),
                                    ('variants', 'evaluation variant')]
            ] if selected else [],
            'error': 'Unknown control. Select a listed control.' if control and not selected else '',
        })

    return router
