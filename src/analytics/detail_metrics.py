"""Shared detail report metrics and missing-value convention."""
SCORES = [
    ('rank', 'Rank'),
    ('stationary_acceptability_pct', 'Stationary acceptability (%)'),
    ('observed_acceptability_pct', 'Observed acceptability (%)'),
]
EVIDENCE = [
    ('acceptable_holding_ms', 'Acceptable holding (ms)'),
    ('unacceptable_holding_ms', 'Unacceptable holding (ms)'),
    ('acceptable_to_unacceptable_transitions', 'User-initiated transitions acceptable to unacceptable'),
    ('unacceptable_to_acceptable_transitions', 'User-initiated transitions unacceptable to acceptable'),
]

UNAVAILABLE = 'N/A'
