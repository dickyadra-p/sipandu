"""Create self-reported synthetic provenance receipts for an existing bound fixture."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from eval_core import read_json
from run_selected import sha256, write_json
from provenance import POLICY_PATH


def prepare(root, binding_path, output):
    root=root.resolve(); binding_path=binding_path.resolve();output=output.resolve()
    if not binding_path.is_relative_to(root) or not output.is_relative_to(root) or output.exists():
        raise ValueError('binding and new output must be inside fixture root')
    binding,_=read_json(binding_path)
    if binding.get('mode')!='synthetic' or not str(binding.get('source_ref','')).startswith('fixture://'):
        raise ValueError('synthetic fixture binding required')
    snapshot=output.parent/'source-snapshot.synthetic.txt'
    content=b'synthetic source snapshot; this is not a Git commit attestation\n'
    if snapshot.exists() and snapshot.read_bytes()!=content:
        raise ValueError('source snapshot fixture differs')
    if not snapshot.exists():snapshot.write_bytes(content)
    snapshot_hash=sha256(content);now=datetime.now(timezone.utc)
    times=[(now-timedelta(seconds=n)).isoformat() for n in (40,30,20,10)]
    expiry=(now+timedelta(minutes=50)).isoformat()
    def receipt(at):return {'state':'current','observed_at':at,'expires_at':expiry}
    components={k:v['sha256'] for k,v in binding['components'].items()}
    commit=binding['source_commit'];candidate=binding['candidate_fingerprint'];build_id='fixture://build/synthetic-1'
    packet={'schema_version':1,'mode':'synthetic',
        'source':receipt(times[0])|{'source_ref':'fixture://source/onboarding','commit':commit,
            'snapshot_path':snapshot.relative_to(root).as_posix(),'snapshot_sha256':snapshot_hash},
        'build':receipt(times[1])|{'builder':'fixture://builder/local','build_id':build_id,
            'source_commit':commit,'source_snapshot_sha256':snapshot_hash,'artifact_sha256':components['build'],'materials':components},
        'capture':receipt(times[2])|{'runner':'fixture://capture/local','build_id':build_id,
            'artifact_sha256':components['build'],'candidate_fingerprint':candidate,'capture_sha256':binding['captures']},
        'target_observation':receipt(times[3])|{'observer':'fixture://observer/local','build_id':build_id,
            'artifact_sha256':components['build'],'candidate_fingerprint':candidate,'materials':components,'target':binding['target']}}
    write_json(output,packet)
    return {'packet':output.relative_to(root).as_posix(), 'policy_sha256':sha256(POLICY_PATH.read_bytes()),
            'limitation':'self-reported synthetic receipts, not verified build or execution'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True)
    p.add_argument('--binding',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(); print(json.dumps(prepare(a.root,a.binding,a.output),indent=2))
