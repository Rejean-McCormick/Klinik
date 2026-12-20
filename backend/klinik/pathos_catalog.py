"""English source-preview catalog. No identity admission or lexical translation."""
from collections import defaultdict
import json
import re
import unicodedata
from .pathos_adapter import readonly


def normalize(value):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD', value.casefold()) if not unicodedata.combining(c)).split())


def display_label(key, source_label):
    # OMIM title syntax: remove only the matching entry prefix and the explicit
    # double-semicolon alias separator. Never truncate a disease description at commas.
    if key.startswith('OMIM:'):
        title=re.sub(r'^[#%+*^]?'+re.escape(key.split(':',1)[1])+r'\s+', '', source_label)
        return title.split(';;',1)[0].strip() or source_label
    return source_label


class Catalog:
    def __init__(self, port):
        with readonly(port.db) as c:
            keys = {r[0] for r in c.execute('SELECT DISTINCT disease_key FROM annotation_index')}
            counts = dict(c.execute("SELECT feature_key,count(*) FROM evidence_group WHERE aspect='phenotype' GROUP BY feature_key"))
        self.names = {}
        self.aliases = defaultdict(set)
        self.features = {}
        with readonly(port.base) as c:
            # Prefer original English Orphanet terminology; retain other source names as search aliases.
            for source in ('Sources/Orphanet/Alignments/en_product1.xml','legacy-index/en_product4.xml','Sources/MONDO/mondo.json'):
                for key,label in c.execute('SELECT key,label FROM source_label WHERE source_id=? ORDER BY key,label',(source,)):
                    if key in keys and label.strip() and label!=key:
                        self.names.setdefault(key,label); self.aliases[key].add(label)
            for key, raw in c.execute("SELECT disease_key,raw_json FROM annotation WHERE source='HPOA' ORDER BY disease_key,locator"):
                name=json.loads(raw).get('disease_name','')
                if key in keys and isinstance(name,str) and name.strip() and name!=key:
                    self.names.setdefault(key,name); self.aliases[key].add(name)
            for key,raw in c.execute("SELECT entity_key,payload FROM source_document WHERE kind='hpo_term'"):
                if key not in counts: continue
                term=json.loads(raw)
                if term.get('is_obsolete') and 'true' in term['is_obsolete']: continue
                names=term.get('name',[])
                if not names: continue
                synonyms=[]
                for value in term.get('synonym',[]):
                    m=re.match(r'^"((?:\\.|[^"\\])*)"\s+(EXACT|BROAD|NARROW|RELATED)\b',value)
                    if m: synonyms.append((m[1],m[2]))
                self.features[key]={'key':key,'label':names[0],'synonyms':synonyms,'count':counts[key]}
        self.source_names=dict(self.names)
        self.names={k:display_label(k,v) for k,v in self.names.items()}
        self.keys=keys
        self.feature_index=[(k,normalize(v['label']),[(s,normalize(s),t) for s,t in v['synonyms']]) for k,v in self.features.items()]
        self.disease_index={k:[normalize(n) for n in names] for k,names in self.aliases.items()}

    def search_features(self, query, limit=20):
        q=normalize(query)
        if not q:return []
        found=[]
        for k,label,aliases in self.feature_index:
            options=[(label,self.features[k]['label'],'label')]+[(norm,s,t) for s,norm,t in aliases]
            hits=[(0 if norm==q else 1 if norm.startswith(q) else 2 if all(w in norm for w in q.split()) else 3, 0 if typ=='label' else 1 if typ=='EXACT' else 2, text,typ) for norm,text,typ in options]
            best=min(hits)
            if best[0]<3 or q==k.casefold():
                item=self.features[k]; found.append((best[0],best[1],item['label'].casefold(),k,{'key':k,'label':item['label'],'count':item['count'],'matched_term':best[2],'match_type':best[3]}))
        return [x[-1] for x in sorted(found)[:limit]]

    def matching_keys(self, query):
        q=normalize(query)
        if not q:return self.keys
        return {k for k,names in self.disease_index.items() if q==k.casefold() or any(all(w in n for w in q.split()) for n in names)} | {k for k in self.keys if q==k.casefold()}
