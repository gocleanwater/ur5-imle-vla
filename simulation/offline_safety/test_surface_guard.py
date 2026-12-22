
import unittest,numpy as np
from surface_guard import SurfaceGuard
TRI=np.array([[[-.01,-.01,0],[.01,-.01,0],[.01,.01,0]],[[-.01,-.01,0],[.01,.01,0],[-.01,.01,0]]])
NORMAL=np.array([[0,0,-1],[0,0,-1]])
class SurfaceTests(unittest.TestCase):
 def setUp(self):self.guard=SurfaceGuard(TRI,NORMAL,['finger','finger'])
 def test_finger_overlap_rejected_with_tcp_center_outside(self):self.assertTrue(self.guard.risky([.105,0,.044],[0,0,.02],[1,0,0,0])[0])
 def test_six_mm_above_block_is_clear(self):self.assertFalse(self.guard.risky([.105,0,.046],[0,0,.02],[1,0,0,0])[0])
 def test_finger_bottom_below_top_is_side_entry(self):self.assertFalse(self.guard.risky([.105,0,.008],[0,0,.02],[1,0,0,0])[0])
 def test_zero_overlap_area_is_clear(self):self.assertFalse(self.guard.risky([.12,0,.044],[0,0,.02],[1,0,0,0])[0])
 def test_rotated_T_outline_is_respected(self):self.assertFalse(self.guard.risky([.105,0,.044],[0,0,.02],[2**-.5,0,0,2**-.5])[0])
 def test_bad_pose_fails_closed(self):self.assertTrue(self.guard.risky([float('nan'),0,.044],[0,0,.02],[1,0,0,0])[0])


class ComponentFilterTests(unittest.TestCase):
 def setUp(self):self.guard=SurfaceGuard(TRI,NORMAL,['finger','finger'])
 def test_rejected_descent_keeps_safe_horizontal_progress(self):
  value,meta=self.guard.filter_target([.105,0,.044],[.106,0,.043],[0,0,.02],[1,0,0,0]);np.testing.assert_allclose(value,[.106,0,.044])
 def test_long_diagonal_descent_is_swept(self):
  value,meta=self.guard.filter_target([.12,0,.06],[.105,0,.038],[0,0,.02],[1,0,0,0]);np.testing.assert_allclose(value,[.105,0,.06])
 def test_side_push_is_unchanged(self):
  target=[.104,0,.007];value,meta=self.guard.filter_target([.105,0,.008],target,[0,0,.02],[1,0,0,0]);np.testing.assert_allclose(value,target)
 def test_horizontal_intrusion_near_top_is_held(self):
  old=[.12,0,.0403];value,meta=self.guard.filter_target(old,[.105,0,.0403],[0,0,.02],[1,0,0,0]);np.testing.assert_allclose(value,old)
 def test_upward_escape_is_not_blocked(self):
  target=[.105,0,.06];value,meta=self.guard.filter_target([.105,0,.039],target,[0,0,.02],[1,0,0,0]);np.testing.assert_allclose(value,target)

class SurfaceDirectionTests(unittest.TestCase):
 def test_steep_side_face_is_not_classified_as_top_press(self):
  tri=np.array([[[-.01,-.01,-.009],[.01,-.01,.089],[.01,.01,.089]]])
  n=np.array([[4.9,0,-1.]])/np.sqrt(4.9**2+1)
  guard=SurfaceGuard(tri,n,['sloped_side'])
  self.assertFalse(guard.risky([0,0,0],[0,0,.02],[1,0,0,0])[0])

if __name__=='__main__':unittest.main()
