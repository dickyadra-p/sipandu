from pathlib import Path
import tempfile
import unittest
import docs_readiness

class DocsReadinessTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.file=self.root/'prd.md';self.file.write_text('# Scope\nREQ-001\n')
        self.manifest={'schema_version':1,'documents':[{'path':'prd.md','required_markers':['# Scope','REQ-001']}]}
    def test_ready_is_only_structural(self):
        r=docs_readiness.assess(self.root,self.manifest);self.assertEqual(r['verdict'],'Ready for review');self.assertEqual(r['actual_approval'],'Not run')
    def test_placeholders_and_missing_markers_hold(self):
        self.file.write_text('# Scope\n{{owner}}\n');r=docs_readiness.assess(self.root,self.manifest)
        self.assertEqual(r['verdict'],'Hold');self.assertEqual(r['documents'][0]['placeholders'],1)
    def test_outside_root_and_absent_file_hold(self):
        for path in ('../secret','missing.md'):
            self.manifest['documents'][0]['path']=path;self.assertEqual(docs_readiness.assess(self.root,self.manifest)['verdict'],'Hold')
    def test_empty_or_duplicate_requirements_fail(self):
        self.manifest['documents'][0]['required_markers']=[]
        with self.assertRaises(ValueError):docs_readiness.assess(self.root,self.manifest)
        self.manifest['documents'][0]['required_markers']=['REQ-001']
        self.manifest['documents'].append(dict(self.manifest['documents'][0]))
        with self.assertRaises(ValueError):docs_readiness.assess(self.root,self.manifest)

if __name__=='__main__':unittest.main()
