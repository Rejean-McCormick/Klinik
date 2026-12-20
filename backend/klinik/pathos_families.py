"""Read-only source classification navigation, never a diagnostic partition.

Orphanet occurrence paths are kept in their own classification. OMIM membership
is a source-declared exact mapping candidate, not a merged identity. All sets
contain distinct source keys, not distinct diseases.
"""
from collections import defaultdict, Counter
import re
from .pathos_adapter import readonly

ROOT = 'all'
UNCLASSIFIED = 'unclassified'
BRANCH_LIMIT = 36

class FamilyIndex:
    def __init__(self, port, keys):
        self.keys = set(keys)
        self.nodes = {}
        self.children = defaultdict(list)
        self.direct = defaultdict(set)
        self.mapped = defaultdict(set)
        self.members = {}
        self.mapping_targets = defaultdict(set)
        with readonly(port.base) as c:
            for subject, obj in c.execute("SELECT subject,object FROM crosswalk WHERE source_id='Sources/Orphanet/Alignments/en_product1.xml' AND relation='E (Exact mapping: the two concepts are equivalent)' AND subject LIKE 'ORPHA:%' AND object LIKE 'OMIM:%'"):
                if obj in self.keys:
                    self.mapping_targets[subject].add(obj)
            labels = {}
            for source,key,label in c.execute("SELECT source_id,key,label FROM source_label WHERE source_id LIKE 'Sources/Orphanet/Classifications/en_product3_%' ORDER BY source_id,key,label"):
                labels.setdefault((source,key),label)
            for source,loc,key,object_key,kind in c.execute("SELECT source_id,locator,subject_key,object_key,kind FROM source_relation WHERE kind IN ('classification_root','classification_membership')"):
                match=re.fullmatch(r'Sources/Orphanet/Classifications/en_product3_(\d+)\.xml',source)
                path=re.fullmatch(r'classification/\d+/root/(\d+(?:/\d+)*)',loc)
                if not match or not path: raise ValueError('Unexpected classification occurrence')
                # Include classification index for future files with multiple classifications.
                id='family:'+match[1]+':'+loc.removeprefix('classification/').replace('/root/','/')
                parent=ROOT if kind=='classification_root' else id.rsplit('/',1)[0]
                label=labels.get((source,key))
                if not label: raise ValueError('Missing English classification label')
                if id in self.nodes: raise ValueError('Duplicate classification occurrence')
                self.nodes[id]={'id':id,'label':label,'source_key':key,'source':source,'locator':loc,'parent':parent,'parent_source_key':object_key}
                self.children[parent].append(id)
                if key in self.keys:self.direct[id].add(key)
                self.mapped[id].update(self.mapping_targets.get(key,()))
        for id,node in self.nodes.items():
            if node['parent']!=ROOT and (node['parent'] not in self.nodes or self.nodes[node['parent']]['source_key']!=node['parent_source_key']): raise ValueError('Classification path and parent disagree')
        # The occurrence path is strictly decreasing in depth: no global taxonomy cycles or cross-tree leakage.
        for id in sorted(self.nodes,key=lambda k:k.count('/'),reverse=True):
            parent=self.nodes[id]['parent']
            self.direct[parent].update(self.direct[id]); self.mapped[parent].update(self.mapped[id])
        self.members={id:self.direct[id]|self.mapped[id] for id in self.nodes}
        self.classified=self.direct[ROOT]|self.mapped[ROOT]
        self.members[ROOT]=self.keys
        self.members[UNCLASSIFIED]=self.keys-self.classified
        self.nodes[UNCLASSIFIED]={'id':UNCLASSIFIED,'label':'Not linked to these classifications','parent':ROOT,'source_key':None,'source':None,'locator':None}
        self.children[ROOT].append(UNCLASSIFIED)
        for children in self.children.values():children.sort(key=lambda x:(x==UNCLASSIFIED,self.nodes[x]['label'].casefold(),x))

    def scope(self, family, universe):
        if family not in self.members:raise ValueError('Unknown classification occurrence')
        return set(universe) if family==ROOT else self.members[family].intersection(universe) if family!=UNCLASSIFIED else set(universe)-self.classified

    def describe(self, family, universe, focus, branch_page=1):
        if type(branch_page) is not int or branch_page<1: raise ValueError("Invalid classification page")
        scope=self.scope(family,universe)
        def stats(id):
            keys=self.scope(id,universe); counts=Counter(focus[k] for k in keys)
            return {**self.nodes[id],'total':len(keys),'direct':len(keys&self.direct[id]),'mapped_candidate':len(keys&self.mapped[id]),'counts':dict(counts)}
        choices=[stats(id) for id in self.children.get(family,()) if self.scope(id,universe)]
        # The classified/unclassified totals and each group are deduplicated independently.
        # Sibling groups can overlap; their sum is deliberately not treated as a total.
        child_union=set().union(*(self.scope(x['id'],universe) for x in choices))
        remaining=scope-child_union
        breadcrumbs=[];cursor=family
        while cursor!=ROOT:
            node=self.nodes[cursor];breadcrumbs.append({'id':cursor,'label':node['label']});cursor=node['parent']
        breadcrumbs=[{'id':ROOT,'label':'All references'},*reversed(breadcrumbs)]
        pages=max(1,(len(choices)+BRANCH_LIMIT-1)//BRANCH_LIMIT);branch_page=min(branch_page,pages)
        return {'format':'klinik.pathos-source-classifications/1','family':family,'classification_source':{k:self.nodes[family][k] for k in ('source_key','source','locator')} if family!=ROOT else None,'breadcrumbs':breadcrumbs,'scope_count':len(scope),'classified_count':len(set(universe)&self.classified),'unclassified_count':len(set(universe)-self.classified),'direct_count':len(scope&self.direct[family]),'mapped_candidate_count':len(scope&self.mapped[family]),'counts':dict(Counter(focus[k] for k in scope)),'children':choices[(branch_page-1)*BRANCH_LIMIT:branch_page*BRANCH_LIMIT],'child_count':len(choices),'branch_page':branch_page,'branch_pages':pages,'not_in_child_count':len(remaining),'overlap_memberships':sum(x['total'] for x in choices)-len(child_union),'source':'Orphanet English product 3; OMIM exact mapping candidates from English product 1','identity_admitted':False}
