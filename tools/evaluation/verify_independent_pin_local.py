"""Run synthetic independent-pin scenarios locally; never authenticate real authorities."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

import ci_review
import prepare_bound_fixture
import synthetic_approval_source
import synthetic_pin_registry
import synthetic_provenance
import synthetic_traceability
from eval_core import read_json

ROOT=Path(__file__).resolve().parents[2]
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path, obj): path.write_text(json.dumps(obj,indent=2)+'\n')


def main(output):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    cases={'pass':0,'no-go':3,'missing-pin':2,'wrong-pin':2,'same-actor':2,'revoked-mandate':2,'changed-crosswalk':2,
           'two-person':0,'two-person-missing-evidence':2,'two-person-revoked-hitl':2,'two-person-no-go':3,
           'two-person-revoked-no-go':3}
    results=[]
    with tempfile.TemporaryDirectory(prefix='.synthetic-pin-',dir=ROOT) as td:
        base=Path(td)
        for name,expected in cases.items():
            d=base/name; commit='6'*40
            m=prepare_bound_fixture.prepare(ROOT,d,commit,include_gen=True)
            if name in ('no-go','two-person-no-go','two-person-revoked-no-go'):
                project,_=read_json(d/'project.json');capture=d/project['inputs']['inference']['captures']; data,_=read_json(capture)
                data['candidate']['cases']['INF-VERSION-repo-access']['effective_model']['version']='synthetic-wrong-version';save(capture,data)
                project['inputs']['inference']['captures_sha256']=digest(capture);save(d/'project.json',project)
                binding,_=read_json(d/'binding.json');binding['captures']['inference']=digest(capture);save(d/'binding.json',binding)
            prov=synthetic_provenance.prepare(ROOT,d/'binding.json',d/'provenance.json')
            trace=synthetic_traceability.prepare(ROOT,d/'binding.json',d/'trace.json')
            synthetic_approval_source.prepare(ROOT,d/'binding.json',d/'manifest.json',d/'decisions.json',d/'authority.json',d/'trace.json',trace['traceability_sha256'])
            pin=synthetic_pin_registry.prepare(ROOT,d/'binding.json',d/'trace.json',d/'pin.json')
            if name.startswith('two-person'):
                record,_=read_json(d/'pin.json'); actors=record['actors']
                actors['pin_publisher']['id']=actors['candidate_author']['id']
                evidence=d/'compensation-evidence.txt'; evidence.write_text('Synthetic peer review and protected configuration.\n')
                owner={'id':actors['pin_reviewer']['id'],'role':'risk_owner','type':'human','state':'active',
                    'mandate':{'state':'current','target':record['target'],'valid_from':'2020-01-01T00:00:00Z','valid_until':'2100-01-01T00:00:00Z'}}
                record['compensation']={'reason':'two person team','control':'peer review and protected configuration',
                    'target':record['target'],'candidate_fingerprint':record['candidate_fingerprint'],'crosswalk_sha256':record['crosswalk_sha256'],
                    'evidence':{'path':evidence.relative_to(ROOT).as_posix(),'sha256':digest(evidence)},
                    'confirmation':{'actor':owner,'status':'Accepted','state':'revoked' if name in ('two-person-revoked-hitl','two-person-revoked-no-go') else 'current',
                        'target':record['target'],'candidate_fingerprint':record['candidate_fingerprint'],'crosswalk_sha256':record['crosswalk_sha256'],
                        'confirmed_at':'2020-01-01T00:00:00Z','expires_at':'2100-01-01T00:00:00Z'}}
                body={k:v for k,v in record['compensation'].items() if k!='confirmation'}
                record['compensation']['confirmation']['compensation_sha256']=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
                if name=='two-person-missing-evidence':record['compensation']['evidence']['path']='missing.txt'
                save(d/'pin.json',record);pin['registry_sha256']=digest(d/'pin.json')
            if name in ('same-actor','revoked-mandate'):
                record,_=read_json(d/'pin.json')
                if name=='same-actor':record['actors']['pin_publisher']['id']=record['actors']['candidate_author']['id']
                else:record['actors']['pin_publisher']['mandate']['state']='revoked'
                save(d/'pin.json',record);pin['registry_sha256']=digest(d/'pin.json')
            if name=='changed-crosswalk':
                record,_=read_json(d/'trace.json');record['plan']['id']='p9999';save(d/'trace.json',record)
            rel=lambda f:f.relative_to(ROOT).as_posix()
            out=d/'result'
            exitcode=ci_review.run_ci(ROOT,rel(d/'project.json'),rel(d/'manifest.json'),rel(d/'inventory.json'),rel(d/'binding.json'),commit,m['catalog_sha256'],out,
                assessment_path=rel(d/'assessment.json'),provenance_path=rel(d/'provenance.json'),expected_provenance_policy_sha256=prov['policy_sha256'],
                approval_source_path=rel(d/'decisions.json'),authority_source_path=rel(d/'authority.json'),
                expected_approval_policy_sha256=digest(ROOT/'tools/evaluation/approval_policy.synthetic.json'),traceability_path=rel(d/'trace.json'),
                pin_registry_path='' if name=='missing-pin' else rel(d/'pin.json'),
                expected_pin_registry_sha256='0'*64 if name=='wrong-pin' else pin['registry_sha256'],require_pin_registry=True)
            summary,_=read_json(out/'ci-review.json'); assert exitcode==expected,(name,exitcode,summary)
            assert summary['verdict']=={0:'Pass',2:'Hold',3:'No-Go'}[expected]
            if name in ('pass','no-go','two-person','two-person-no-go'): assert summary['pin_registry_verdict']=='Ready for review'
            if name in ('missing-pin','wrong-pin','same-actor','revoked-mandate','two-person-missing-evidence','two-person-revoked-hitl','two-person-revoked-no-go'): assert summary['pin_registry_verdict']=='Hold'
            if name=='changed-crosswalk': assert summary['traceability_verdict']=='Hold'
            archive=output/(name+'.zip')
            with ZipFile(archive,'x',ZIP_DEFLATED) as z:
                for f in d.rglob('*'):
                    if f.is_file():z.write(f,f.relative_to(d).as_posix())
            results.append({'scenario':name,'exit':exitcode,'verdict':summary['verdict'],
                'pin_registry':summary['pin_registry_verdict'],'traceability':summary['traceability_verdict'],
                'registry_sha256':pin['registry_sha256'],'archive_sha256':digest(archive)})
    (output/'results.json').write_text(json.dumps({'mode':'synthetic-local','results':results},indent=2)+'\n')
    print(json.dumps(results,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);main(p.parse_args().output)
