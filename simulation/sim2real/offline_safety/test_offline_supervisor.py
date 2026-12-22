
import unittest,numpy as np
from surface_guard import SurfaceGuard
from offline_supervisor import decide
from test_stall_detector import series
class SupervisorTests(unittest.TestCase):
 def setUp(self):
  triangles=np.array([[[-.01,-.01,0],[.01,-.01,0],[.01,.01,0]],[[-.01,-.01,0],[.01,.01,0],[-.01,.01,0]]]);self.guard=SurfaceGuard(triangles,[[0,0,-1],[0,0,-1]],['finger','finger'])
 def test_uncertain_block_pose_defaults_to_stop(self):
  old=[.105,0,.008];r=decide(self.guard,old,[.104,0,.008],[0,0,.02],[1,0,0,0],[])
  self.assertTrue(r['stop_required']);np.testing.assert_allclose(r['target'],old)
 def test_height_loop_requests_stop_before_more_actions(self):
  old=[.105,0,.008];r=decide(self.guard,old,[.104,0,.008],[0,0,.02],[1,0,0,0],series('loop'),block_pose_reliable=True);self.assertTrue(r['stop_required'])
 def test_trusted_normal_side_push_passes(self):
  target=[.104,0,.008];r=decide(self.guard,[.105,0,.008],target,[0,0,.02],[1,0,0,0],series('moving'),block_pose_reliable=True);self.assertFalse(r['stop_required']);np.testing.assert_allclose(r['target'],target)
 def test_trusted_dangerous_descent_is_filtered(self):
  r=decide(self.guard,[.105,0,.044],[.106,0,.043],[0,0,.02],[1,0,0,0],[],block_pose_reliable=True);self.assertFalse(r['stop_required']);np.testing.assert_allclose(r['target'],[.106,0,.044])
if __name__=='__main__':unittest.main()
