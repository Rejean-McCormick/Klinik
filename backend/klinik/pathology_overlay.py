"""Pure, synthetic-only pruning core. No persistence or external I/O."""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

FORMAT = 'klinik.pathology-overlay/1'
STATES = frozenset({'present', 'absent', 'unknown', 'not_assessed'})
ACTIVE = frozenset({'present', 'absent'})


@dataclass(frozen=True, slots=True)
class Rule:
    kind: str
    source: str
    lr: float | None = None
    log_lr: float = 0.0


@dataclass(frozen=True, slots=True)
class Condition:
    id: str
    label: str
    branch: str | None
    critical: bool
    log_prior: float | None
    rules: Mapping[tuple[str, str], Rule]


@dataclass(frozen=True, slots=True)
class Reference:
    version: str
    groups: Mapping[str, str]
    conditions: tuple[Condition, ...]


def _mapping(value):
    if not isinstance(value, dict):
        raise ValueError('Expected an object in reference')
    return value


def _string(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Expected a nonempty reference string')
    return value


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise ValueError('Expected a finite number')
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError('Expected a finite number') from exc
    if not math.isfinite(result):
        raise ValueError('Expected a finite number')
    return result


def compile_reference(reference: dict) -> Reference:
    """Validate every rule, including inactive rules, and freeze a snapshot."""
    reference = _mapping(reference)
    if reference.get('scope') != 'synthetic':
        raise ValueError('Only versioned synthetic reference packages are supported')
    version = _string(reference.get('version'))
    groups = {_string(k): _string(_mapping(v).get('group'))
              for k, v in _mapping(reference.get('features')).items()}
    raw_conditions = reference.get('conditions')
    if not isinstance(raw_conditions, list) or not raw_conditions:
        raise ValueError('Expected a nonempty condition list')
    conditions = []
    seen = set()
    for raw in raw_conditions:
        raw = _mapping(raw)
        cid = _string(raw.get('id'))
        if cid in seen:
            raise ValueError('Duplicate condition identifier')
        seen.add(cid)
        prior = raw.get('prior')
        log_prior = None
        if prior is not None:
            prior = _number(prior)
            if not 0 < prior < 1:
                raise ValueError('Prior must be strictly between zero and one, or missing')
            log_prior = math.log(prior) - math.log1p(-prior)
        branch = raw.get('branch')
        if branch is not None:
            branch = _string(branch)
        critical = raw.get('critical', False)
        if not isinstance(critical, bool):
            raise ValueError('Critical must be boolean')
        rules = {}
        for feature, states in _mapping(raw.get('rules', {})).items():
            if feature not in groups:
                raise ValueError('Unknown rule feature')
            for state, rule in _mapping(states).items():
                if state not in ACTIVE:
                    raise ValueError('Unsupported rule state')
                rule = _mapping(rule)
                kind, source = rule.get('kind'), _string(rule.get('source'))
                if kind == 'formal_exclusion':
                    rules[feature, state] = Rule(kind, source)
                elif kind == 'likelihood_ratio':
                    lr = _number(rule.get('value'))
                    if lr <= 0:
                        raise ValueError('Likelihood ratio must be finite and strictly positive')
                    rules[feature, state] = Rule(kind, source, lr, math.log(lr))
                else:
                    raise ValueError('Unsupported rule kind')
        conditions.append(Condition(cid, _string(raw.get('label')), branch, critical,
                                    log_prior, MappingProxyType(rules)))
    return Reference(version, MappingProxyType(groups), tuple(conditions))


def project(reference: dict, observations: dict[str, str], threshold: float = 0.01) -> dict:
    """Compatibility entrypoint for CLI/tests; repeated callers compile once."""
    return project_compiled(compile_reference(reference), observations, threshold)


def project_compiled(reference: Reference, observations: dict[str, str], threshold: float = 0.01) -> dict:
    threshold = _number(threshold)
    if not 0 <= threshold <= 1:
        raise ValueError('Threshold must be between 0 and 1')
    for key, value in _mapping(observations).items():
        if key not in reference.groups or not isinstance(value, str) or value not in STATES:
            raise ValueError('Unknown observation or observation state')
    active = sorted((k, v) for k, v in observations.items() if v in ACTIVE)
    groups = Counter(reference.groups[key] for key, _ in active)
    rows = []
    branch_index = {}
    counts = Counter()
    for condition in reference.conditions:
        log_odds = condition.log_prior
        exclusions, missing, dependent, applied = [], [], [], []
        for key, value in active:
            rule = condition.rules.get((key, value))
            if rule is None:
                missing.append(key)
            elif rule.kind == 'formal_exclusion':
                exclusions.append({'feature': key, 'source': rule.source})
            elif groups[reference.groups[key]] > 1:
                dependent.append(key)
            elif log_odds is not None:
                log_odds += rule.log_lr
                applied.append({'feature': key, 'lr': rule.lr, 'source': rule.source})
        if exclusions:
            probability, status = 0.0, 'formally_excluded'
        elif log_odds is None or missing or dependent:
            probability, status = None, 'unquantified'
        else:
            probability = (1 / (1 + math.exp(-log_odds)) if log_odds >= 0
                           else math.exp(log_odds) / (1 + math.exp(log_odds)))
            # Preserve the distinction between numerical saturation and logical zero/one.
            probability = min(math.nextafter(1.0, 0.0), max(math.nextafter(0.0, 1.0), probability))
            status = 'below_threshold' if probability < threshold else 'retained'
        visible = status not in {'formally_excluded', 'below_threshold'} or condition.critical
        row = {'id': condition.id, 'label': condition.label, 'branch': condition.branch,
               'probability': probability, 'status': status, 'critical': condition.critical,
               'visible': visible, 'formal_exclusions': exclusions, 'missing_rules': missing,
               'dependent_features': dependent, 'applied_rules': applied}
        rows.append(row)
        counts[status] += 1
        if condition.branch is not None:
            b = branch_index.setdefault(condition.branch, {'id': condition.branch, 'count': 0,
                                        'formally_excluded': True, 'visible': False})
            b['count'] += 1
            b['formally_excluded'] &= status == 'formally_excluded'
            b['visible'] |= visible
    rows.sort(key=lambda r: (r['status'] == 'formally_excluded', r['probability'] is None,
                             -(r['probability'] or 0), r['id']))
    return {'format': FORMAT, 'scope': 'synthetic', 'reference_version': reference.version,
            'threshold': threshold, 'observations': dict(observations), 'conditions': rows,
            'branches': [branch_index[k] for k in sorted(branch_index)], 'counts': dict(counts),
            'coverage': 'synthetic_only', 'clinical_use': False}
