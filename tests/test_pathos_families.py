"""Real pinned source classifications: no identity or diagnostic inference."""
import os
import pytest
from medikristal import pathos_workshop as w
from medikristal.pathos_catalog import display_label
from tests.conftest import signed_token

@pytest.fixture(scope='module')
def context():
    if not all(os.getenv(k) for k in ('PATHOS_MEDICAL_ROOT','PATHOS_STAGING_ROOT')):pytest.skip('Explicit Pathos releases required')
    p=w.get_port();return p,w.catalog_for(p),w.families_for(p)

def run(context,states=None,**kwargs):
    p,c,f=context;return w.project_evidence(p,states or {},universe='annotated',catalog=c,families=f,focus_filter='auto',**kwargs)

def test_partition_and_overlaps(context):
    p,c,f=context;n=run(context)['navigation']
    assert len(f.nodes)==48262 and len(f.children['all'])==35
    assert n['scope_count']==12880 and n['classified_count']==7728 and n['unclassified_count']==5152
    assert n['direct_count']==4355 and n['mapped_candidate_count']==3373
    assert n['overlap_memberships']>0 and n['not_in_child_count']==0
    assert sum(x['total'] for x in n['children'])-n['overlap_memberships']==12880
    assert n['identity_admitted'] is False

def test_cumulative_scope_independent(context):
    s={}
    for key,expected in zip(w.FEATURES,(56,8,3,0)):
        s[key]='present'; root=run(context,s);sub=run(context,s,family='family:184:0/0')
        assert root['counts']==sub['counts'] and root['retained']==sub['retained']==12880
        assert root['counts'].get('all_active_documented',0)==expected
        assert sub['navigation']['scope_count']==198
        assert all(r['id'] in context[2].members['family:184:0/0'] for r in sub['conditions'])
        assert all(r['probability'] is None for r in sub['conditions'])
    assert root['filtered_count']==2253 and sub['filtered_count']==38

def test_branch_and_unclassified(context):
    p,c,f=context;root=run(context,family='family:156:0/0')['navigation'];child=root['children'][0]['id'];sub=run(context,family=child)['navigation']
    assert [x['id'] for x in sub['breadcrumbs']]==['all','family:156:0/0',child]
    assert f.members[child]<=f.members['family:156:0/0']
    u=run(context,family='unclassified');assert u['filtered_count']==5152 and u['navigation']['scope_count']==5152
    assert not set(x['id'] for x in u['conditions'])&f.classified
    with pytest.raises(ValueError):run(context,family='invalid')

def test_large_branch_bounded(context):
    p,c,f=context;parent=max((k for k in f.children if k!='all'),key=lambda k:sum(bool(f.members[x]) for x in f.children[k]))
    a=run(context,family=parent)['navigation'];b=run(context,family=parent,branch_page=2)['navigation']
    assert a['branch_pages']>1 and len(a['children'])==36
    assert {x['id'] for x in a['children']}.isdisjoint(x['id'] for x in b['children'])
    assert a['counts']==b['counts'] and a['overlap_memberships']==b['overlap_memberships']

def test_source_names(context):
    _,c,_=context
    assert c.names['OMIM:111400']!=c.source_names['OMIM:111400']
    assert c.source_names['OMIM:111400'].startswith('#111400')
    assert display_label('ORPHA:1','Disease, subtype, description')=='Disease, subtype, description'
    assert display_label('OMIM:123456','#123456 Disease, subtype;;Synonym')=='Disease, subtype'

def test_http_scope(client,monkeypatch,context):
    monkeypatch.setenv('KLINIK_PATHOS_WORKSHOP','1');monkeypatch.setenv('MEDIKRISTAL_LOCAL_EPISODE_DEMO','1');monkeypatch.setenv('MEDIKRISTAL_ENV','test')
    url='/api/v2/pathos-workshop/explore';h={'Authorization':'Bearer '+signed_token('t','reviewer',['pathos:review'])}
    assert client.post(url,json={'states':{},'family':'unclassified'}).status_code==401
    assert client.post(url,json={'states':{},'family':'unknown'},headers=h).status_code==422
    d=client.post(url,json={'states':{},'family':'unclassified'},headers=h);assert d.status_code==200 and d.json()['filtered_count']==5152
