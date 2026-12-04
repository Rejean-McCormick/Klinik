"""Local, opt-in Pathos candidate-evidence port. No clinical or canonical authority."""
from __future__ import annotations

import argparse
from contextlib import closing, contextmanager
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from typing import Iterable, Protocol

MEDICAL_SHA = 'adae4f223ed709742163f680dda521ef41695c26f02e030aceefff8c15ff608d'
BASE_SHA = 'dabec937fba520476e4964de59efe8b033028de404b5f64127228a054848a60b'
IDENTITY_SHA = '1d4106f5058efc463edc1aef4ecfb2879fe99f731dd003749fc4f8ecb54419ca'
PACK_TOOL_SHA = '6c94ffd8f8f9619d17afcd0548037d95fda40e93b6ade6bc43e36d1edd27bba1'
PACK_PIN_SHA = 'cdb7df8e63ea609c3cda368de012e210f7a07e0d4d86c315ac0059ae996a030e'
PROFILE = 'klinik.pathos-candidate-evidence/1'
SOURCE_KEY = re.compile(r'[A-Za-z0-9_.:-]{1,160}')
FEATURE_KEY = re.compile(r'HP:[0-9]{7}')
QID = re.compile(r'Q[1-9][0-9]*')

class PathosUnavailable(RuntimeError):
    """Evidence unavailable; must not be interpreted as absence of disease."""


def sha256(path: Path) -> str:
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify(path: Path, digest: str) -> None:
    try:
        if not path.is_file() or sha256(path) != digest:
            raise PathosUnavailable(f'Input missing or digest mismatch: {path.name}')
    except OSError as e:
        raise PathosUnavailable(f'Cannot verify input: {path.name}') from e


@contextmanager
def readonly(path: Path):
    try:
        # The owner must keep these digest-pinned release files immutable.
        if any(Path(str(path) + suffix).exists() for suffix in ('-wal', '-journal', '-shm')):
            raise PathosUnavailable('Mutable SQLite sidecar detected')
        with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as conn:
            conn.row_factory = sqlite3.Row
            conn.execute('PRAGMA query_only=ON')
            yield conn
    except (sqlite3.Error, OSError) as e:
        raise PathosUnavailable('Pathos evidence store unavailable') from e


def rows(conn, sql, args=()):
    return [dict(r) for r in conn.execute(sql, args)]


def checked_key(key: str, pattern=SOURCE_KEY):
    if not isinstance(key, str) or not pattern.fullmatch(key):
        raise ValueError('Expected a structured source identifier, not free text')
    return key


def envelope(**kwargs):
    return dict(profile=PROFILE, status='private_candidate_evidence_only', clinical_use=False,
                identity_admitted=False, formal_exclusion_enabled=False,
                probability_inference_enabled=False, release_sha256=MEDICAL_SHA, **kwargs)


@dataclass(frozen=True)
class Observation:
    feature_key: str
    state: str  # present, absent, unknown; not a diagnosis
    def __post_init__(self):
        checked_key(self.feature_key, FEATURE_KEY)
        if self.state not in ('present', 'absent', 'unknown'):
            raise ValueError('Invalid observation state')


class MedicalKnowledgePort(Protocol):
    def profile(self, source_key: str, *, original: bool = False) -> dict: ...
    def feature(self, feature_key: str) -> dict: ...
    def qid(self, qid: str) -> dict: ...
    def evaluate(self, observations: Iterable[Observation], universe: Iterable[str] | None = None) -> dict: ...


class PathosMedicalAdapter:
    """One validated local release, multiple read-only requests. Instantiate once per process."""
    def __init__(self, medical_root: Path, staging_root: Path):
        self.db = Path(medical_root).resolve() / 'medical-read-model.sqlite3'
        private = Path(staging_root).resolve() / 'private-data'
        self.base = private / 'pathos-layered.sqlite3'
        verify(self.db, MEDICAL_SHA)
        verify(self.base, BASE_SHA)
        verify(private / 'identity-overlay.sqlite3', IDENTITY_SHA)
        with readonly(self.db) as c:
            meta = {r['key']: json.loads(r['value']) for r in c.execute('SELECT key,value FROM metadata')}
            if (meta.get('format') != 'pathos.medical-read-model/1'
                or meta.get('status') != 'private_candidate_only'
                or any(meta.get(k) is not False for k in ('formal_exclusion_enabled','clinical_use','probability_inference_enabled'))
                or meta.get('inputs') != {'pathos-layered.sqlite3':BASE_SHA,'identity-overlay.sqlite3':IDENTITY_SHA}):
                raise PathosUnavailable('Unexpected medical read-model contract')

    def profile(self, source_key: str, *, original: bool = False) -> dict:
        key = checked_key(source_key)
        with readonly(self.db) as c:
            ident = rows(c,'SELECT * FROM identity_candidate WHERE key=?',(key,))
            ann = rows(c,'SELECT * FROM annotation_index WHERE disease_key=? ORDER BY aspect,active_feature_key,source,locator',(key,))
            detail = rows(c,'SELECT * FROM medical_detail WHERE disease_key=? ORDER BY kind,source_id,locator,ordinal',(key,))
            rel = rows(c,'SELECT * FROM relation_index WHERE subject_key=? ORDER BY kind,source_id,locator,ordinal',(key,))
            logical = rows(c,'SELECT * FROM logical_definition WHERE entity_key=? ORDER BY source_id,locator',(key,))
            groups = rows(c,'SELECT * FROM evidence_group WHERE disease_key=? ORDER BY aspect,feature_key',(key,))
        for r in detail:
            r['detail'] = json.loads(r.pop('detail_json'))
        if original:
            # Deduplicate bulky source documents within one response; retain every locator.
            documents = {}
            with readonly(self.base) as b:
                for r in ann:
                    raw = b.execute('SELECT raw_json FROM annotation WHERE source=? AND locator=?',(r['source'],r['locator'])).fetchone()
                    if raw is None: raise PathosUnavailable('Missing original annotation')
                    r['original'] = json.loads(raw[0])
                for records, kind in ((detail,'orphanet_disorder_record'),(logical,'logicalDefinitionAxioms')):
                    for r in records:
                        ref = (r['source_id'],r['locator'],kind)
                        if ref not in documents:
                            raw = b.execute('SELECT payload FROM source_document WHERE source_id=? AND locator=? AND kind=?',ref).fetchone()
                            if raw is None: raise PathosUnavailable('Missing original source document')
                            documents[ref] = raw[0]
            originals = [dict(source_id=k[0],locator=k[1],kind=k[2],payload=v) for k,v in documents.items()]
        else:
            originals = []
        return envelope(source_key=key, identity_candidates=ident, annotations=ann, details=detail,
                        relations=rel, logical_definitions=logical, evidence_groups=groups,
                        original_documents=originals, original_requested=original,
                        evidence_status='retrieved' if any((ann,detail,rel,logical)) else 'unknown')

    def feature(self, feature_key: str) -> dict:
        key = checked_key(feature_key, FEATURE_KEY)
        with readonly(self.db) as c:
            groups = rows(c,'SELECT * FROM evidence_group WHERE feature_key=? AND aspect=? ORDER BY disease_key',(key,'phenotype'))
        return envelope(feature_key=key, evidence_groups=groups, evidence_status='retrieved' if groups else 'unknown')

    def evidence_slice(self, universe: Iterable[str], features: Iterable[str]) -> list[dict]:
        """Bounded exact source-key slice, preserving occurrence locators and polarity."""
        keys = sorted(set(checked_key(k) for k in universe))
        feats = sorted(set(checked_key(f, FEATURE_KEY) for f in features))
        if len(keys) > 64 or len(feats) > 64:
            raise ValueError('Evidence slice limited to 64 source keys and 64 features')
        if not keys or not feats:
            return []
        expr = "CASE WHEN feature_status='active' THEN active_feature_key ELSE feature_key END"
        sql = (f"SELECT *, {expr} AS group_feature_key FROM annotation_index "
               f"WHERE disease_key IN ({','.join('?' for _ in keys)}) AND aspect='phenotype' "
               f"AND ({expr}) IN ({','.join('?' for _ in feats)}) "
               "ORDER BY disease_key,group_feature_key,source,locator")
        with readonly(self.db) as c:
            return rows(c, sql, keys+feats)

    def english_labels(self, universe: Iterable[str]) -> dict[str, str]:
        """Bounded source preview labels, not admitted dictionary entries or translations."""
        keys = sorted(set(checked_key(k) for k in universe))
        if len(keys) > 64:
            raise ValueError('Label slice limited to 64 keys')
        if not keys:
            return {}
        sources = ('Sources/Orphanet/Alignments/en_product1.xml',
                   'legacy-index/en_product4.xml', 'legacy-index/hp.obo',
                   'Sources/MONDO/mondo.json')
        sql = (f"SELECT key,label,source_id FROM source_label WHERE key IN ({','.join('?' for _ in keys)}) "
               f"AND source_id IN ({','.join('?' for _ in sources)}) ORDER BY key,label,source_id")
        with readonly(self.base) as c:
            candidates = rows(c, sql, keys+list(sources))
        labels = {}
        for r in sorted(candidates, key=lambda r:(sources.index(r['source_id']),r['label'])):
            labels.setdefault(r['key'],r['label'])
        return labels

    def qid(self, qid: str) -> dict:
        checked_key(qid,QID)
        with readonly(self.db) as c:
            keys = rows(c,'SELECT * FROM identity_candidate WHERE qid=? ORDER BY status,key',(qid,))
        return envelope(qid=qid, source_keys=keys, merge_allowed=False)

    def evaluate(self, observations: Iterable[Observation], universe: Iterable[str] | None = None) -> dict:
        """Cumulative evidence retrieval, not a ranked differential. Never removes a hypothesis."""
        obs = {}
        for item in observations:
            if not isinstance(item,Observation): raise ValueError('Expected Observation')
            if item.feature_key in obs and obs[item.feature_key] != item.state:
                raise ValueError('Conflicting observation states; resolve in private episode overlay')
            obs[item.feature_key] = item.state
        if len(obs)>256: raise ValueError('Observation limit exceeded (256 distinct features)')
        with readonly(self.db) as c:
            keys = sorted(set(checked_key(k) for k in universe)) if universe is not None else [r[0] for r in c.execute('SELECT DISTINCT disease_key FROM annotation_index ORDER BY disease_key')]
            allowed = set(keys)
            match = {}
            for feature,state in sorted(obs.items()):
                if state == 'unknown': continue
                for r in rows(c,'SELECT * FROM evidence_group WHERE feature_key=? AND aspect=? ORDER BY disease_key',(feature,'phenotype')):
                    if r['disease_key'] in allowed:
                        match.setdefault(r['disease_key'],[]).append(dict(observed_state=state, **r))
        items = [dict(source_key=k, evidence_groups=match.get(k,[]),
                      unknown_features=sorted(set(obs)-{r['feature_key'] for r in match.get(k,[])}),
                      decision='retained_unqualified', posterior=None) for k in keys]
        return envelope(observations=[dict(feature_key=k,state=v) for k,v in sorted(obs.items())],
                        universe_kind='explicit_source_keys' if universe is not None else 'annotated_source_keys_not_exhaustive',
                        candidates=items, retained=len(keys), excluded=0,
                        candidates_with_retrieved_groups=len(match),
                        interpretation='Groups are reference evidence only; no inference from absence, no evidence pooling, no ranking.')


class PackReadAdapter:
    """Explicitly invoked read-only Pack producer. Output is wrapped as private rehearsal only."""
    def __init__(self, pack_root: Path, framework_root: Path):
        self.pack = Path(pack_root).resolve()
        self.framework = Path(framework_root).resolve()
        verify(self.pack/'tools/v11_integration.py', PACK_TOOL_SHA)
        verify(self.pack/'contracts/v11-framework-pin.json', PACK_PIN_SHA)

    def view(self, staging_root: Path, locale: str = 'en', timeout: int = 300) -> dict:
        # Only the supplied Staging 01 rehearsal is supported; never infer canonical readiness.
        if locale != 'en': raise ValueError('Staging 01 has only the English catalog declared')
        root = Path(staging_root).resolve()/'design/rehearsal-v11'
        paths = {k: root/v for k,v in {'registry':'identity-registry.json','graph':'semantic-graph.json',
                                      'crosswalk':'external-crosswalk.json','catalog':'dictionaries/catalog.json'}.items()}
        for k,p in paths.items(): verify(p, REHEARSAL_SHA[k])
        verify(self.pack/'tools/v11_integration.py', PACK_TOOL_SHA)
        verify(self.pack/'contracts/v11-framework-pin.json', PACK_PIN_SHA)
        command = [sys.executable,'-I','-B',str(self.pack/'tools/v11_integration.py'),'view','--framework',str(self.framework)]
        for k,p in paths.items(): command += ['--'+k,str(p)]
        command += ['--locale',locale]
        try:
            result = subprocess.run(command, capture_output=True, encoding='utf-8', timeout=timeout, check=True)
            view = json.loads(result.stdout)
        except (OSError, subprocess.SubprocessError, ValueError) as e:
            raise PathosUnavailable('Pinned Integration Pack view failed; no fallback to a fabricated view') from e
        src = view.get('source',{})
        if (view.get('profile') != 'kristal.integration.read-view/v11.0-draft.1' or view.get('derived_only') is not True
            or view.get('requested_locale') != locale or src.get('framework_version') != '11.0.0-draft.4'
            or any(src.get(k+'_sha256') != REHEARSAL_SHA[k] for k in paths)
            or any('accepted_external_exact' in r for r in view['presentation'])):
            raise PathosUnavailable('Unexpected Pack view or accepted mapping in rehearsal')
        if view['assertions'] != json.loads(paths['graph'].read_text(encoding='utf-8'))['assertions']:
            raise PathosUnavailable('Pack view changed source assertions')
        return envelope(kind='pack_rehearsal_view', publication_allowed=False, view=view)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--medical-root',type=Path); p.add_argument('--staging-root',type=Path,required=True)
    sub=p.add_subparsers(dest='command',required=True)
    for mode in ('profile','feature','qid'):
        s=sub.add_parser(mode);s.add_argument('key')
        if mode=='profile':s.add_argument('--original',action='store_true')
    s=sub.add_parser('observe');s.add_argument('--present',action='append',default=[]);s.add_argument('--absent',action='append',default=[]);s.add_argument('--unknown',action='append',default=[]);s.add_argument('--disease',action='append')
    s=sub.add_parser('pack-view');s.add_argument('--pack-root',type=Path,required=True);s.add_argument('--framework-root',type=Path,required=True)
    a=p.parse_args()
    if a.command=='pack-view': data=PackReadAdapter(a.pack_root,a.framework_root).view(a.staging_root)
    else:
        if a.medical_root is None:p.error('--medical-root required for medical commands')
        adapter=PathosMedicalAdapter(a.medical_root,a.staging_root)
        if a.command=='observe':data=adapter.evaluate([Observation(k,s) for s in ('present','absent','unknown') for k in getattr(a,s)],a.disease)
        elif a.command=='profile':data=adapter.profile(a.key,original=a.original)
        else:data=getattr(adapter,a.command)(a.key)
    print(json.dumps(data,ensure_ascii=True,indent=2))


REHEARSAL_SHA = {'registry': 'e02827f6704d2a28948af3f27d53d0602730f2adb0f0f05279292291239e6134', 'graph': 'ba9fe8c9fc10f743c9451bc4fcea77b1b76ad3f59ac5d4b3137d0c43fcd67653', 'crosswalk': 'd04d06a3c43120e126d2c1062dcd79d7780b0518116c99444ecf53164eae3ba9', 'catalog': '658751a2bbc217153e53d4705dd639d4ae9e01626d39dc28f9775001fd893b70'}

if __name__ == "__main__":
    main()
