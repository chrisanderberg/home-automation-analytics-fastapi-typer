"""Snapshot-backed HTML reports for one control."""
from pathlib import Path
from analytics.calculations import Evidence, ranking, comparison, REPORT_FIELDS
from analytics.rank_colors import rank_colors, LEGEND

import psycopg
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates


def report_router(url: str) -> APIRouter:
    router = APIRouter()
    templates = Jinja2Templates(directory=str(Path(__file__).parent / 'templates'))

    @router.get('/reports', response_class=HTMLResponse)
    def report(request: Request, control: str = '', variant: str = '', mode: str = 'single', before: str = '', after: str = '') -> HTMLResponse:
        error = '' if mode in ('single', 'compare') else 'Unknown report mode'
        selections = [before, after] if mode == 'compare' else [variant]
        evidence: list[Evidence] = []
        variants: list[str] = []
        with psycopg.connect(url) as connection:
            connection.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
            controls = [row[0] for row in connection.execute('SELECT id FROM controls ORDER BY id')]
            if control:
                if control not in controls:
                    error = 'Unknown control'
                else:
                    variants = [row[0] for row in connection.execute(
                        'SELECT id FROM variants WHERE control_id = %s ORDER BY id', (control,))]
                    if any(value and value not in variants for value in selections):
                        error = 'Unknown evaluation variant for this control'
                    elif all(selections):
                        evidence = [Evidence(*row) for row in connection.execute('''
                            SELECT model, condition, variant, acceptable_holding_ms,
                            unacceptable_holding_ms, acceptable_to_unacceptable_transitions,
                            unacceptable_to_acceptable_transitions FROM evidence
                            WHERE control_id = %s AND variant = ANY(%s)''', (control, selections))]
            elif any(selections):
                error = 'Select a control before an evaluation variant'
        compared = comparison(evidence, before, after) if mode == 'compare' and all(selections) else []
        common = sorted([row for row in compared if row['comparison_status'] == 'compared'],
                        key=lambda row: (int(row['right_rank']), row['model'], row['condition']))
        rows = [dict(zip(REPORT_FIELDS, values)) for values in ranking(evidence)]
        return templates.TemplateResponse(request=request, name='report.html', context={
            'mode': mode, 'before': before, 'after': after, 'common': common,
            'compared': compared, 'left_colors': rank_colors(row['left_rank'] for row in common),
            'right_colors': rank_colors(row['right_rank'] for row in common),
            'empty_variants': [value for value in selections if value and not any(row.variant == value for row in evidence)],
            'controls': controls, 'variants': variants, 'control': control,
            'variant': variant, 'error': error, 'rows': rows,
            'models': sorted({row.model for row in evidence}),
            'conditions': sorted({row.condition for row in evidence}),
            'cells': {(row['model'], row['condition']): row for row in rows},
            'colors': rank_colors(row['rank'] for row in rows), 'legend': LEGEND,
        }, status_code=404 if error else 200)

    return router
