"""Check selected local project documents for unresolved template placeholders.

This cannot establish SOP compliance, factual completeness, or human approval.
"""
import argparse
import json
from pathlib import Path
import re
import sys
from consistency_check import local_file
from gate_check import load


def assess(root, manifest):
    if not isinstance(manifest,dict) or type(manifest.get('schema_version')) is not int or manifest['schema_version']!=1:
        raise ValueError('invalid document manifest')
    entries=manifest.get('documents')
    if not isinstance(entries,list) or not entries:raise ValueError('documents must be a nonempty list')
    rows=[]; seen=set();root=root.resolve(strict=True)
    for item in entries:
        if not isinstance(item,dict) or not isinstance(item.get('path'),str):raise ValueError('invalid document entry')
        path=item['path'];markers=item.get('required_markers')
        if path in seen:raise ValueError('duplicate document path')
        seen.add(path)
        if not isinstance(markers,list) or not markers or any(not isinstance(x,str) or not x.strip() for x in markers):
            raise ValueError('required markers missing')
        try:
            data=local_file(root,path).read_text(encoding='utf-8')
            placeholders=len(re.findall(r'\{\{[^{}]*\}\}',data))
            missing=[m for m in markers if m not in data]
            rows.append({'path':path,'placeholders':placeholders,'missing_markers':missing,'status':'Hold' if placeholders or missing else 'Ready for review'})
        except (OSError,UnicodeError,ValueError) as e:
            rows.append({'path':path,'status':'Hold','error':str(e)})
    return {'verdict':'Hold' if any(x['status']=='Hold' for x in rows) else 'Ready for review',
            'documents':rows,'actual_approval':'Not run',
            'limitation':'Checks placeholders and literal markers only; official SOP, meaning, authority and provenance still require review.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True)
    a=p.parse_args()
    try:result=assess(a.root,load(a.manifest))
    except (OSError,ValueError,TypeError) as exc:result={'verdict':'Hold','error':str(exc)}
    print(json.dumps(result,indent=2));return 0 if result['verdict']=='Ready for review' else 2

if __name__=='__main__':sys.exit(main())
