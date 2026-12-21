import copy
from datetime import datetime,timezone
import unittest
import approval_adapter_fixture as contract

class ApprovalAdapterFixtureTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime.fromisoformat('2026-12-18T09:00:00+00:00')
        self.target={'project':'fixture','scope':'pilot','revision':'candidate-a'}
        self.req={'mode':'synthetic','decision_key':'business-release','target':self.target,
                  'permitted_roles':['business-owner'],'max_snapshot_age_seconds':300,'expected_source_ref':'fixture://approval'}
        self.snapshot={'mode':'synthetic','fetch_status':'available','source_ref':'fixture://approval',
                       'verified_transport':True,'verified_authority':True,'fetched_at':'2026-12-18T08:59:00Z',
                       'decision':{'decision_key':'business-release','target':self.target,'actor_type':'human',
                                   'actor':'fixture-owner','role':'business-owner','status':'Approved','state':'current',
                                   'observed_at':'2026-12-18T08:55:00Z','expires_at':'2026-12-18T10:00:00Z'}}
    def assess(self):return contract.assess(self.req,self.snapshot,self.now)
    def test_valid_fixture_is_not_real_approval(self):
        x=self.assess();self.assertEqual(x['verdict'],'Ready for human review');self.assertEqual(x['actual_approval'],'Not run')
    def test_missing_source_and_identity_hold(self):
        for field,value in [('fetch_status','unavailable'),('verified_transport',False),('verified_authority',False),('source_ref','https://example.org')]:
            with self.subTest(field=field):
                old=self.snapshot[field];self.snapshot[field]=value;self.assertEqual(self.assess()['verdict'],'Hold');self.snapshot[field]=old
    def test_revoked_expired_wrong_actor_role_target_hold(self):
        for field,value in [('state','revoked'),('status','Requested'),('actor_type','agent'),('role','engineer'),('target',{}),('expires_at','2026-12-18T08:58:00Z')]:
            with self.subTest(field=field):
                old=self.snapshot['decision'][field];self.snapshot['decision'][field]=value;self.assertEqual(self.assess()['verdict'],'Hold');self.snapshot['decision'][field]=old
    def test_stale_snapshot_and_live_mode_hold(self):
        self.snapshot['fetched_at']='2026-12-18T08:00:00Z';self.assertEqual(self.assess()['verdict'],'Hold')
        self.snapshot['fetched_at']='2026-12-18T08:59:00Z';self.req['mode']='live';self.assertEqual(self.assess()['verdict'],'Hold')
    def test_missing_request_and_source_binding_hold(self):
        self.req['decision_key']='';self.snapshot['decision']['decision_key']='';self.assertEqual(self.assess()['verdict'],'Hold')
        self.req['decision_key']='business-release';self.snapshot['decision']['decision_key']='business-release'
        self.req['expected_source_ref']='fixture://different';self.assertEqual(self.assess()['verdict'],'Hold')
    def test_missing_or_invalid_roster_holds(self):
        for roles in (None,[],['']):
            self.req['permitted_roles']=roles;self.assertEqual(self.assess()['verdict'],'Hold')

if __name__=='__main__':unittest.main()
