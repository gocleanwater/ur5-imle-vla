
"""Offline decision adapter only. Never sends robot commands."""
import numpy as np
from stall_detector import analyze_window
def decide(guard,old,target,block_position,block_quaternion,history,block_pose_reliable=False):
 old=np.asarray(old,float);requested=np.asarray(target,float)
 if old.shape!=(3,)or not np.isfinite(old).all():return {'target':None,'stop_required':True,'reason':'invalid prior target'}
 if not block_pose_reliable:return {'target':old.tolist(),'stop_required':True,'reason':'unreliable block pose'}
 if requested.shape!=(3,)or not np.isfinite(requested).all():return {'target':old.tolist(),'stop_required':True,'reason':'invalid requested target'}
 status=analyze_window(history)
 if status['should_stop']:return {'target':old.tolist(),'stop_required':True,'reason':status['status'],'stall_metrics':status['metrics']}
 filtered,detail=guard.filter_target(old,requested,block_position,block_quaternion)
 return {'target':filtered.tolist(),'stop_required':False,'guard_intervened':detail['intervened'],'guard_detail':detail,'reason':'filtered proposal'if detail['intervened']else 'proposal unchanged'}
