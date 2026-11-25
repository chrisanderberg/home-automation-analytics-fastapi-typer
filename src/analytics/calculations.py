"""Pure exact evidence calculations shared by offline and web reports.

Inputs are evidence for one control. Ranking takes one variant; comparison
recomputes ranks over the common rankable population. Presenters choose their
final row order and unavailable-value markers. No I/O occurs here.
"""
from dataclasses import dataclass
from fractions import Fraction

EVIDENCE_FIELDS = ('model', 'condition', 'variant', 'acceptable_holding_ms', 'unacceptable_holding_ms',
                   'acceptable_to_unacceptable_transitions', 'unacceptable_to_acceptable_transitions')
REPORT_FIELDS = (*EVIDENCE_FIELDS[:3], 'rank', 'stationary_acceptability_pct',
                 'observed_acceptability_pct', *EVIDENCE_FIELDS[3:], 'status', 'reasons')

@dataclass(frozen=True)
class Evidence:
    model: str
    condition: str
    variant: str
    acceptable: int
    unacceptable: int
    au: int
    ua: int

    @property
    def score(self) -> Fraction:
        return Fraction(self.ua * self.acceptable,
                        self.au * self.unacceptable + self.ua * self.acceptable)


def percentage(value: Fraction) -> str:
    # Round the exact ratio to six decimal percentage places, ties to even.
    units = round(value * 100_000_000)
    sign = '-' if units < 0 else ''
    units = abs(units)
    return f'{sign}{units // 1_000_000}.{units % 1_000_000:06d}'


def unranked_reasons(row: Evidence) -> list[str]:
    reasons = []
    if row.acceptable == 0:
        reasons.append('zero acceptable holding duration')
    if row.unacceptable == 0:
        reasons.append('zero unacceptable holding duration')
    if row.au == row.ua == 0:
        reasons.append('no user-initiated transitions')
    return reasons


def ranking(rows: list[Evidence]) -> list[list[str]]:
    rankable = [row for row in rows if not unranked_reasons(row)]
    unranked = [row for row in rows if unranked_reasons(row)]
    ordered = sorted(rankable, key=lambda row: (-row.score, row.model, row.condition))
    ordered += sorted(unranked, key=lambda row: (row.model, row.condition))
    output = []
    previous = None
    position = 0
    for index, row in enumerate(ordered, start=1):
        reasons = unranked_reasons(row)
        rank_value = stationary = ''
        status = 'unranked'
        if not reasons:
            score = row.score
            if score != previous:
                position = index
            previous = score
            rank_value, stationary = str(position), percentage(score)
            status = 'ranked'
            if row.au == 0 or row.ua == 0:
                status = 'one_direction_only'
                reasons.append('only one transition direction observed')
        duration = row.acceptable + row.unacceptable
        observed = percentage(Fraction(row.acceptable, duration)) if duration else ''
        output.append([row.model, row.condition, row.variant, rank_value, stationary, observed,
                       str(row.acceptable), str(row.unacceptable), str(row.au), str(row.ua),
                       status, ';'.join(reasons)])
    return output


SIDE_FIELDS = REPORT_FIELDS[3:]
COMPARISON_FIELDS = ('model', 'condition', 'left_variant', 'right_variant',
                     *(f'{side}_{field}' for side in ('left', 'right') for field in SIDE_FIELDS),
                     'rank_change', 'stationary_change_pp', 'comparison_status', 'exclusion_reasons')


def comparison(rows: list[Evidence], left: str, right: str) -> list[dict[str, str]]:
    sides = [{(row.model, row.condition): row for row in rows if row.variant == variant}
             for variant in (left, right)]
    common = {key for key in sides[0].keys() & sides[1].keys()
              if not unranked_reasons(sides[0][key]) and not unranked_reasons(sides[1][key])}
    shared_reports = []
    for side in sides:
        shared_reports.append({(values[0], values[1]): dict(zip(REPORT_FIELDS, values))
                               for values in ranking([side[key] for key in common])})
    ordered = sorted(common, key=lambda key: (int(shared_reports[0][key]['rank']), *key))
    ordered += sorted((sides[0].keys() | sides[1].keys()) - common)
    output = []
    for key in ordered:
        result = dict.fromkeys(COMPARISON_FIELDS, '')
        result.update(model=key[0], condition=key[1], left_variant=left, right_variant=right,
                      comparison_status='compared' if key in common else 'excluded')
        exclusions = []
        for index, label in enumerate(('left', 'right')):
            evidence = sides[index].get(key)
            if evidence is None:
                report = dict.fromkeys(SIDE_FIELDS, '')
                report.update(status='absent', reasons='absent')
                exclusions.append(f'{label}: absent')
            else:
                report = (shared_reports[index][key] if key in common
                          else dict(zip(REPORT_FIELDS, ranking([evidence])[0])))
                if key not in common:
                    report['rank'] = ''
                    exclusions.extend(f'{label}: {reason}' for reason in unranked_reasons(evidence))
            result.update({f'{label}_{field}': report[field] for field in SIDE_FIELDS})
        if key in common:
            result['rank_change'] = str(int(result['right_rank']) - int(result['left_rank']))
            result['stationary_change_pp'] = percentage(sides[1][key].score - sides[0][key].score)
        result['exclusion_reasons'] = ';'.join(exclusions)
        output.append(result)
    return output


