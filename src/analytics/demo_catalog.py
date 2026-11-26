"""Deterministic demo inputs, independent of service and report calculations."""
from dataclasses import dataclass

Counters = tuple[int, int, int, int]


@dataclass(frozen=True)
class Definition:
    id: str
    description: str


@dataclass(frozen=True)
class Observation:
    key: str
    model: str
    condition: str
    variant: str
    counters: Counters


@dataclass(frozen=True)
class Control:
    definition: Definition
    models: tuple[Definition, ...]
    conditions: tuple[Definition, ...]
    variants: tuple[Definition, ...]
    observations: tuple[Observation, ...]
    # Independently specified totals, ordered as model, condition, variant, counters.
    expected_evidence: tuple[tuple[str, str, str, Counters], ...]


@dataclass(frozen=True)
class Scenario:
    name: str
    version: int
    description: str
    controls: tuple[Control, ...]
    expectations: tuple[str, ...]


OVERVIEW = Scenario(
    'overview', 1, 'Populated standalone rankings and signed comparison movement.',
    (Control(
        Definition('overview-v1-control', 'Overview control'),
        (Definition('alpha', 'First strategy'), Definition('beta', 'Second strategy'),
         Definition('gamma', 'Third strategy')),
        (Definition('occupied', 'Observed while occupied'),),
        (Definition('before-v1', 'Initial acceptability definition'),
         Definition('after-v1', 'Revised acceptability definition')),
        tuple(Observation(f'overview-v1-{variant}-{model}', model, 'occupied', variant, counters)
              for variant, model, counters in (
                  ('before-v1', 'alpha', (100, 100, 1, 3)),
                  ('before-v1', 'beta', (100, 100, 1, 1)),
                  ('before-v1', 'gamma', (100, 100, 3, 1)),
                  ('after-v1', 'alpha', (100, 100, 3, 1)),
                  ('after-v1', 'beta', (100, 100, 1, 3)),
                  ('after-v1', 'gamma', (100, 100, 1, 1)))),
        (('alpha', 'occupied', 'before-v1', (100, 100, 1, 3)),
         ('beta', 'occupied', 'before-v1', (100, 100, 1, 1)),
         ('gamma', 'occupied', 'before-v1', (100, 100, 3, 1)),
         ('alpha', 'occupied', 'after-v1', (100, 100, 3, 1)),
         ('beta', 'occupied', 'after-v1', (100, 100, 1, 3)),
         ('gamma', 'occupied', 'after-v1', (100, 100, 1, 1))),
    ),),
    (
        'All combinations use condition occupied; observed acceptability is 50.000000%.',
        'before-v1: alpha 75.000000% rank 1; beta 50.000000% rank 2; gamma 25.000000% rank 3.',
        'after-v1: beta 75.000000% rank 1; gamma 50.000000% rank 2; alpha 25.000000% rank 3.',
        'Comparison uses all three combinations; standalone and shared-population ranks agree.',
        'alpha: -50.000000 percentage points, ↓ 2; beta: +25.000000, ↑ 1; gamma: +25.000000, ↑ 1.',
        'Rank colors: 1 rgb(85,255,0); 2 rgb(255,255,0); 3 rgb(255,84,0).',
        'Diagnostics: none; exclusions: none.',
    ),
)

CATALOG = (OVERVIEW,)
