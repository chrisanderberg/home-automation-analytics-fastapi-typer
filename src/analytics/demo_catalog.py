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
    # Expected totals, ordered as model, condition, variant, counters.
    # Single-submission examples use the input row; report expectations are independent.
    expected_evidence: tuple[tuple[str, str, str, Counters], ...]


@dataclass(frozen=True)
class Scenario:
    name: str
    version: int
    description: str
    controls: tuple[Control, ...]
    expectations: tuple[str, ...]
    service_supported: bool = True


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


def example(name: str, rows: tuple[tuple[str, str, Counters], ...],
            variants: tuple[str, ...] = ('sample-v1',),
            models: tuple[str, ...] = ()) -> Control:
    """One complete submission per row; no calculation of report expectations."""
    return Control(
        Definition(name + '-v1-control', name),
        tuple(Definition(m, m) for m in dict.fromkeys((*models, *(r[0] for r in rows)))),
        (Definition('occupied', 'Occupied'),),
        tuple(Definition(v, v) for v in variants),
        tuple(Observation(f'{name}-v1-{v}-{m}', m, 'occupied', v, c) for m, v, c in rows),
        tuple((m, 'occupied', v, c) for m, v, c in rows),
    )


TIES = Scenario('ties', 1, 'Competition ranks and midpoint colors.', tuple(
    example('ties-' + name, tuple((model, 'sample-v1', counters) for model, counters in rows))
    for name, rows in (
        ('groups', (('a', (100, 100, 1, 3)), ('b', (100, 100, 1, 3)),
                    ('c', (100, 100, 3, 1)), ('d', (100, 100, 3, 1)))),
        ('top', (('a', (100, 100, 1, 3)), ('b', (100, 100, 1, 3)),
                 ('c', (100, 100, 1, 3)), ('d', (100, 100, 3, 1)))),
        ('bottom', (('a', (100, 100, 1, 3)), ('b', (100, 100, 3, 1)),
                    ('c', (100, 100, 3, 1)), ('d', (100, 100, 3, 1)))),
        ('all', (('a', (100, 100, 1, 1)), ('b', (100, 100, 1, 1)), ('c', (100, 100, 1, 1)))),
        ('singleton', (('a', (100, 100, 1, 1)),)),
    )
), (
    'All controls use occupied/sample-v1. Overview supplies unique ranks.',
    'ties-groups: a,b 75.000000% rank 1; c,d 25.000000% rank 3.',
    'ties-top: a,b,c 75.000000% rank 1; d 25.000000% rank 4.',
    'ties-bottom: a 75.000000% rank 1; b,c,d 25.000000% rank 2.',
    'ties-all: a,b,c 50.000000% rank 1; ties-singleton: a 50.000000% rank 1.',
    'ties-groups colors: a,b rgb(127,255,0); c,d rgb(255,127,0).',
    'ties-top colors: a,b,c rgb(191,255,0); d rgb(255,63,0).',
    'ties-bottom colors: a rgb(63,255,0); b,c,d rgb(255,191,0).',
    'All-tied and singleton colors: rgb(255,255,0).',
))

DIAGNOSTICS = Scenario('diagnostics', 1, 'Absent, unrankable and boundary scores.', (
    Control(
        Definition('diagnostics-v1-control', 'Diagnostics'),
        tuple(Definition(m, m) for m in (
            'absent', 'zero-acceptable', 'zero-unacceptable', 'no-transitions',
            'multiple', 'zero', 'hundred')),
        (Definition('occupied', 'Occupied'), Definition('away', 'Away')),
        (Definition('sample-v1', 'Sample'),),
        tuple(Observation(f'diagnostics-v1-{model}', model, condition, 'sample-v1', counters)
              for model, condition, counters in (
                  ('zero-acceptable', 'occupied', (0, 100, 1, 1)),
                  ('zero-unacceptable', 'occupied', (100, 0, 1, 1)),
                  ('no-transitions', 'occupied', (100, 100, 0, 0)),
                  ('multiple', 'occupied', (0, 100, 0, 0)),
                  ('zero', 'occupied', (100, 100, 1, 0)),
                  ('hundred', 'occupied', (100, 100, 0, 1)),
                  ('absent', 'away', (100, 100, 0, 0)))),
        (('zero-acceptable', 'occupied', 'sample-v1', (0, 100, 1, 1)),
         ('zero-unacceptable', 'occupied', 'sample-v1', (100, 0, 1, 1)),
         ('no-transitions', 'occupied', 'sample-v1', (100, 100, 0, 0)),
         ('multiple', 'occupied', 'sample-v1', (0, 100, 0, 0)),
         ('zero', 'occupied', 'sample-v1', (100, 100, 1, 0)),
         ('hundred', 'occupied', 'sample-v1', (100, 100, 0, 1)),
         ('absent', 'away', 'sample-v1', (100, 100, 0, 0))),
    ),
), (
    'occupied/sample-v1: hundred 100.000000% rank 1; zero 0.000000% rank 2.',
    'Both ranked rows warn: only one transition direction observed.',
    'zero-acceptable: zero acceptable holding duration; zero-unacceptable: zero unacceptable holding duration.',
    'no-transitions: no user-initiated transitions; multiple: zero acceptable holding duration and no user-initiated transitions.',
    'absent/occupied has no evidence; absent/away is observed but has no transitions.',
))

COMPARISON = Scenario('comparison', 1, 'Exclusions and common-population ranks.', (
    example('comparison', (
        ('excluded', 'before-v1', (100, 100, 1, 9)),
        ('a', 'before-v1', (100, 100, 1, 3)), ('b', 'before-v1', (100, 100, 1, 1)),
        ('a', 'after-v1', (100, 100, 3, 1)), ('b', 'after-v1', (100, 100, 1, 3)),
    ), ('before-v1', 'after-v1')),
    example('comparison-disjoint', (
        ('a', 'before-v1', (100, 100, 1, 1)), ('b', 'after-v1', (100, 100, 1, 1)),
    ), ('before-v1', 'after-v1')),
), (
    'comparison/occupied: before standalone excluded rank 1, a rank 2, b rank 3.',
    'Common a,b: a 1 to 2, down 1, -50.000000 pp; b 2 to 1, up 1, +25.000000 pp.',
    'excluded is absent after and excluded. Disjoint control has no common rankable population.',
))

PRECISION = Scenario('precision', 1, 'Large counters, unequal near ties and long identifiers.', (
    example('precision', (
        ('higher-' + 'strategy-' * 12, 'sample-v1', (9007199254740993, 9007199254740992, 1, 1)),
        ('lower-' + 'strategy-' * 12, 'sample-v1', (9007199254740992, 9007199254740992, 1, 1)),
    )),
), (
    'occupied/sample-v1: higher-strategy row rank 1; lower-strategy row rank 2.',
    'Both display 50.000000%; higher exact score is 9007199254740993/18014398509481985.',
    'Higher acceptable holding duration is exactly 9007199254740993, beyond browser safe integers.',
))

EMPTY = Scenario('empty', 1, 'Intentional registered variants without evidence.', (
    example('empty', (), ('before-v1', 'after-v1'), ('a',)),
), (
    'Intentional empty: before-v1 and after-v1 have no observations.',
    'An empty CSV cannot encode registered definitions; offline commands show empty evidence, not proof of registered definitions.',
))

CLI_ONLY = Scenario('cli-only', 1, 'CLI-only all-zero observations and Unicode identifiers.', (
    example('cli-only', (('灯', 'sample-v1', (0, 0, 0, 0)),)),
), (
    'CLI-only, offline-only: service rejects Unicode identifiers and all-zero submissions.',
    '灯/occupied/sample-v1 is unranked: zero acceptable holding duration; zero unacceptable holding duration; no user-initiated transitions.',
), service_supported=False)

CATALOG = (OVERVIEW, TIES, DIAGNOSTICS, COMPARISON, PRECISION, EMPTY, CLI_ONLY)
