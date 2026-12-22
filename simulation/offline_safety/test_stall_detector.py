
import unittest,math
from stall_detector import analyze_window
def series(kind):
 rows=[]
 for i in range(241):
  t=i*.05;z=.055+.006*math.sin(2*math.pi*t/4)
  x=.7 if kind!='moving'else .7+.04*t/12
  if kind=='descending':z=.15-.10*t/12
  if kind=='jitter':z=.055+.0001*math.sin(2*math.pi*t/.15)
  target=[x,.2,z];tcp=target.copy()
  if kind=='tracking':tcp[2]=.15
  rows.append({'t':t,'tcp':tcp,'target':target})
 return rows
class StallTests(unittest.TestCase):
 def test_height_loop_requests_stop(self):
  r=analyze_window(series('loop'));self.assertEqual(r['status'],'vertical_loop');self.assertTrue(r['should_stop'])
 def test_horizontal_progress_is_not_stall(self):self.assertFalse(analyze_window(series('moving'))['should_stop'])
 def test_one_way_descent_is_not_stall(self):self.assertFalse(analyze_window(series('descending'))['should_stop'])
 def test_sensor_jitter_is_not_stall(self):self.assertFalse(analyze_window(series('jitter'))['should_stop'])
 def test_tracking_error_is_reported_separately(self):self.assertEqual(analyze_window(series('tracking'))['status'],'tracking_error')
 def test_short_window_does_not_claim_stall(self):
  r=analyze_window(series('loop')[:20]);self.assertEqual(r['status'],'insufficient_data');self.assertFalse(r['should_stop'])
 def test_nonfinite_input_fails_closed(self):
  rows=series('loop');rows[8]['tcp'][0]=float('nan');r=analyze_window(rows);self.assertEqual(r['status'],'invalid_data');self.assertTrue(r['should_stop'])
 def test_reversed_timestamps_fail_closed(self):
  rows=series('loop');rows[8]['t']=-1;r=analyze_window(rows);self.assertEqual(r['status'],'invalid_data');self.assertTrue(r['should_stop'])


class GuardBlockedTests(unittest.TestCase):
 def test_repeated_guard_rejection_without_progress_requests_stop(self):
  rows=series('loop')
  for i,row in enumerate(rows):row['tcp'][2]=row['target'][2]=.055;row['guard_intervened']=i%10==0
  r=analyze_window(rows);self.assertEqual(r['status'],'guard_blocked_without_progress');self.assertTrue(r['should_stop'])
 def test_guard_interventions_during_horizontal_progress_do_not_stop(self):
  rows=series('moving')
  for i,row in enumerate(rows):row['guard_intervened']=i%10==0
  self.assertFalse(analyze_window(rows)['should_stop'])

if __name__=='__main__':unittest.main()
