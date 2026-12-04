"""Engineering-only cumulative Pathos evidence projection, never clinical inference.

The fixed sample is selected for technical coverage, not as a medical differential.
Source IDs are kept distinct, and every candidate survives every observation state.
"""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
from pathlib import Path
import os
import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from .config import load_settings
from .pathos_adapter import Observation, PathosMedicalAdapter, PathosUnavailable
from .security import AuthContext, auth_context
from .pathos_catalog import Catalog
from .pathos_families import FamilyIndex, ROOT

FORMAT = 'klinik.pathos-workshop/1'
PERMISSION = 'pathos:review'
# Labels from source_label: Orphanet English and HPO. OMIM key deliberately unlabelled.
FEATURES = {
    'HP:0000246': 'Sinusitis',
    'HP:0000365': 'Hearing impairment',
    'HP:0001508': 'Failure to thrive',
    'HP:0002069': 'Bilateral tonic-clonic seizure',
}
SAMPLE = {
    'ORPHA:586': 'Cystic fibrosis',
    'ORPHA:811': 'Shwachman-Diamond syndrome',
    'ORPHA:583': 'Mucopolysaccharidosis type 6',
    'ORPHA:99886': 'Transient neonatal diabetes mellitus',
    'ORPHA:83471': 'T-cell immunodeficiency with thymic aplasia',
    'ORPHA:955': 'Hajdu-Cheney syndrome',
    'ORPHA:910': 'Xeroderma pigmentosum',
    'OMIM:121201': 'OMIM:121201 (source key)',
    'ORPHA:999999999': 'Uncovered fictional control (not a disease)',
}

PAGE_SIZE = 9
FOCUSES = ('not_assessed', 'all_active_documented', 'some_active_documented', 'no_active_documentation')

class WorkshopRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    states: dict[str, Literal['present','absent','unknown','not_assessed']]
    universe: Literal['sample','annotated'] = 'sample'
    focus_filter: Literal['all','not_assessed','all_active_documented','some_active_documented','no_active_documentation'] = 'all'
    page: int = Field(default=1, ge=1, le=2000, strict=True)

class ExploreRequest(WorkshopRequest):
    universe: Literal['sample','annotated'] = 'annotated'
    focus_filter: Literal['auto','all','not_assessed','all_active_documented','some_active_documented','no_active_documentation'] = 'auto'
    query: str = Field(default='',max_length=120)
    family: str = Field(default=ROOT,max_length=240)
    branch_page: int = Field(default=1,ge=1,le=2000,strict=True)

class SearchRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    query: str = Field(min_length=1,max_length=120)


def project_evidence(port: PathosMedicalAdapter, states: dict, *, universe='sample', focus_filter='all', page=1, catalog=None, query='', family=ROOT, branch_page=1, families=None) -> dict:
    """Recompute documentary focus; return one page without changing the retained universe."""
    labels_by_feature = FEATURES if catalog is None else {k:v['label'] for k,v in catalog.features.items()}
    if not isinstance(states, dict) or (catalog is None and set(states)!=set(FEATURES)) or len(states)>24 or not set(states)<=set(labels_by_feature):
        raise ValueError('Invalid fictional observation keys (maximum 24)')
    if any(not isinstance(v, str) or v not in ('present','absent','unknown','not_assessed') for v in states.values()):
        raise ValueError('Invalid observation state')
    if universe not in ('sample','annotated') or focus_filter not in ('auto','all',*FOCUSES) or type(page) is not int or not 1 <= page <= 2000:
        raise ValueError('Invalid documentary view')
    active = {k for k, v in states.items() if v in ('present','absent')}
    obs = [Observation(k, 'unknown' if v == 'not_assessed' else v) for k, v in states.items()]
    evidence = port.evaluate(obs, universe=SAMPLE if universe=='sample' else None)
    keys = {r['source_key'] for r in evidence['candidates']}
    if (evidence['excluded'] != 0 or evidence['retained'] != len(keys)
            or len(keys) != len(evidence['candidates'])
            or (universe=='sample' and keys != set(SAMPLE))
            or evidence['clinical_use'] is not False or evidence['identity_admitted'] is not False):
        raise PathosUnavailable('Unexpected candidate-evidence projection')
    index = []
    counts = Counter()
    focus_by_key = {}
    scope = families.scope(family, keys) if families is not None else keys
    matches = catalog.matching_keys(query) if catalog is not None and query else None
    for item in evidence['candidates']:
        if item['posterior'] is not None or item['decision'] != 'retained_unqualified':
            raise PathosUnavailable('Unexpected inference in candidate evidence')
        documented = len(item['evidence_groups'])
        focus = ('not_assessed' if not active else 'all_active_documented' if documented == len(active)
                 else 'some_active_documented' if documented else 'no_active_documentation')
        counts[focus] += 1
        focus_by_key[item['source_key']] = focus
        if item['source_key'] in scope and (matches is None or item['source_key'] in matches):
            index.append((item['source_key'], focus, item))
    if focus_filter == 'auto':
        view_counts = Counter(r[1] for r in index)
        focus_filter = ('all' if not active else 'all_active_documented' if view_counts['all_active_documented'] else 'some_active_documented' if view_counts['some_active_documented'] else 'all')
    index = [r for r in index if focus_filter=='all' or r[1]==focus_filter]
    if catalog is None:
        index.sort(key=lambda r:r[0])
    else:
        index.sort(key=lambda r:(-len(r[2]['evidence_groups']) if active else 0, catalog.names.get(r[0],'\uffff').casefold(), r[0]))  # documentary coverage only
    total_pages = max(1, (len(index)+PAGE_SIZE-1)//PAGE_SIZE)
    page = min(page,total_pages)
    selected = index[(page-1)*PAGE_SIZE:page*PAGE_SIZE]
    page_keys = [k for k,_,_ in selected]
    annotations = port.evidence_slice(page_keys, active)
    labels = (catalog.names if catalog is not None else port.english_labels(page_keys)) if universe=='annotated' else ({**SAMPLE, **{k:catalog.names[k] for k in SAMPLE if k in catalog.names}} if catalog is not None else SAMPLE)
    groups_by_pair = {}
    for a in annotations:
        groups_by_pair.setdefault((a['disease_key'], a['group_feature_key']), []).append(a)
    rows = []
    for key,focus,item in selected:
        by_feature = {g['feature_key']: g for g in item['evidence_groups']}
        trace = []
        for f, state in sorted(states.items()):
            group = by_feature.get(f)
            refs = groups_by_pair.get((key,f), []) if f in active else []
            if f not in active:
                status = 'not_assessed' if state == 'not_assessed' else 'unknown_observation'
            elif not group:
                status = 'no_reference_group'
            else:
                pos, neg = group['positive_count'], group['negative_count']
                if group['occurrences'] != len(refs):
                    raise PathosUnavailable('Evidence locators do not match group')
                status = ('mixed_reference' if pos and neg else 'positive_reference' if pos else
                          'negative_or_zero_reference' if neg else 'unclassified_reference')
            trace.append(dict(feature_key=f, label=labels_by_feature[f], observation_state=state,
                              status=status, group=group, annotations=refs))
        rows.append(dict(id=key, label=labels.get(key,key), source_label=catalog.source_names.get(key, labels.get(key,key)) if catalog is not None else labels.get(key,key),
                         classification_membership=("direct" if key in families.direct[family] else "source_exact_mapping_candidate" if key in families.mapped[family] else "not_linked" if key not in families.classified else "not_in_classification") if families is not None else None,
                         focus=focus, documented_features=len(by_feature),
                         active_features=len(active), visible=True, probability=None,
                         critical_status='unknown_unqualified', decision='retained_unqualified', trace=trace))
    # Reference coverage for unassessed fixed features only, not test or information-gain ranking.
    coverage = [dict(feature_key=f, label=labels_by_feature[f],
                     sample_keys_with_reference=sum(g['disease_key'] in keys for g in port.feature(f)['evidence_groups']),
                     sample_size=len(keys)) for f in FEATURES if f not in active and f in labels_by_feature]
    return dict(format=FORMAT, scope='fictional_observations_real_candidate_reference',
                clinical_use=False, identity_admitted=False, formal_exclusion_enabled=False,
                probability_inference_enabled=False, critical_status_qualified=False,
                release_sha256=evidence['release_sha256'], observations=states,
                features={k:labels_by_feature[k] for k in states}, universe=universe, universe_kind=evidence['universe_kind'],
                sample_size=len(keys), retained=len(keys), excluded=0, query=query,
                catalog_size=len(catalog.features) if catalog is not None else len(FEATURES), named_entries=len(catalog.names) if catalog is not None else None,
                focus_filter=focus_filter, filtered_count=len(index), page=page, total_pages=total_pages,
                page_size=PAGE_SIZE, counts=dict(counts), conditions=rows, unassessed_reference_coverage=coverage,
                navigation=families.describe(family, keys, focus_by_key, branch_page) if families is not None else None,
                interpretation='Documentation focus only. Neither presence nor absence of a reference group establishes a diagnosis, exclusion, or probability.')


router = APIRouter(include_in_schema=False)

def enabled():
    if os.getenv('MEDIKRISTAL_ENV','development') not in {'development','test'}:
        raise HTTPException(404)
    s = load_settings()
    if (os.getenv('KLINIK_PATHOS_WORKSHOP') != '1' or s.environment not in {'development','test'}
            or not s.local_episode_demo or len(s.auth_secret) < 32
            or (s.allow_test_token and s.environment != 'test')):
        raise HTTPException(404)
    return s


def reviewer(_: object = Depends(enabled), ctx: AuthContext = Depends(auth_context)):
    if not ctx.permits(PERMISSION):
        raise HTTPException(403, detail='Pathos workshop permission required')
    return ctx

@lru_cache(maxsize=1)
def _adapter(medical: str, staging: str):
    return PathosMedicalAdapter(Path(medical), Path(staging))


def get_port():
    medical = os.getenv('PATHOS_MEDICAL_ROOT')
    staging = os.getenv('PATHOS_STAGING_ROOT')
    if not medical or not staging:
        raise PathosUnavailable('Explicit release paths required')
    return _adapter(medical, staging)

@router.get('/pathos-workshop')
def page(s=Depends(enabled)):
    return FileResponse(s.frontend_dir/'pathos-workshop.html', headers={'Cache-Control':'no-store'})

@router.get('/pathos-workshop.js')
def script(s=Depends(enabled)):
    return FileResponse(s.frontend_dir/'pathos-workshop.js', media_type='application/javascript', headers={'Cache-Control':'no-store'})

@router.post('/api/v2/pathos-workshop/project')
def projection(body: WorkshopRequest, _=Depends(reviewer)):
    # Reject unknown keys before opening the reference; no patient/episode state is accepted.
    if set(body.states) != set(FEATURES):
        raise HTTPException(422, detail='Exactly the fixed fictional observation keys are required')
    try:
        return project_evidence(get_port(), body.states, universe=body.universe, focus_filter=body.focus_filter, page=body.page)
    except PathosUnavailable as exc:
        raise HTTPException(503, detail='Pinned Pathos candidate evidence unavailable') from exc
    except ValueError as exc:
        raise HTTPException(422, detail='Invalid fictional observation snapshot') from exc


@lru_cache(maxsize=1)
def catalog_for(port):
    return Catalog(port)

@lru_cache(maxsize=1)
def families_for(port):
    return FamilyIndex(port,catalog_for(port).keys)

@router.post('/api/v2/pathos-workshop/search')
def search_features(body: SearchRequest, _=Depends(reviewer)):
    try:
        return {'items':catalog_for(get_port()).search_features(body.query)}
    except PathosUnavailable as exc:
        raise HTTPException(503, detail='Reference catalog unavailable') from exc

@router.post('/api/v2/pathos-workshop/explore')
def explore(body: ExploreRequest, _=Depends(reviewer)):
    try:
        port=get_port()
        return project_evidence(port,body.states,universe=body.universe,focus_filter=body.focus_filter,page=body.page,catalog=catalog_for(port),query=body.query,family=body.family,branch_page=body.branch_page,families=families_for(port))
    except PathosUnavailable as exc:
        raise HTTPException(503, detail='Pinned Pathos candidate evidence unavailable') from exc
    except ValueError as exc:
        raise HTTPException(422, detail='Invalid fictional observation snapshot') from exc

@router.get('/pathos-visual/{asset}')
def visual_asset(asset: str, s=Depends(enabled)):
    # Flat, explicit module namespace; never serve arbitrary repository files.
    if not re.fullmatch(r'(?:k-[0-9a-f]{20}|MatrixProfileView|TraceabilityView|MultiscaleLayerView|svelte-runtime|bridge|projection)\.mjs', asset):
        raise HTTPException(404)
    path = s.frontend_dir / ('kv-' + asset)
    if not path.is_file() or path.is_symlink():
        raise HTTPException(404)
    return FileResponse(path, media_type='application/javascript', headers={'Cache-Control':'no-store'})
