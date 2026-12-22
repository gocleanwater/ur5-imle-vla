
"""Offline warning only: this module never connects to a robot."""
import math,statistics
def analyze_window(samples):
 def result(status,stop,metrics=None):return {'status':status,'should_stop':stop,'metrics':metrics or {}}
 if not samples:return result('insufficient_data',False)
 try:
  t=[float(s['t'])for s in samples];p=[[float(v)for v in s['tcp']]for s in samples];q=[[float(v)for v in s['target']]for s in samples]
  if any(len(v)!=3 for v in p+q)or not all(math.isfinite(v)for v in t+[x for row in p+q for x in row])or any(b<=a for a,b in zip(t,t[1:])):return result('invalid_data',True)
 except (KeyError,TypeError,ValueError):return result('invalid_data',True)
 duration=t[-1]-t[0]
 if len(samples)<60 or duration<11.95:return result('insufficient_data',False,{'duration_s':duration,'samples':len(samples)})
 gap=max(b-a for a,b in zip(t,t[1:]))
 if gap>2:return result('insufficient_data',False,{'max_sampling_gap_s':gap})
 def stats(rows):
  xy=math.hypot(max(v[0]for v in rows)-min(v[0]for v in rows),max(v[1]for v in rows)-min(v[1]for v in rows))
  z=[v[2]for v in rows];accepted=z[0];travel=0.;lo=hi=z[0];direction=0;turns=0
  for value in z[1:]:
   if abs(value-accepted)>=.0005:travel+=abs(value-accepted);accepted=value
   if direction==0:
    lo=min(lo,value);hi=max(hi,value)
    if value-lo>=.002:direction=1;hi=value
    elif hi-value>=.002:direction=-1;lo=value
   elif direction==1:
    hi=max(hi,value)
    if hi-value>=.002:turns+=1;direction=-1;lo=value
   else:
    lo=min(lo,value)
    if value-lo>=.002:turns+=1;direction=1;hi=value
  return {'xy_span_mm':xy*1000,'z_travel_mm':travel*1000,'z_turns':turns}
 actual=stats(p);command=stats(q);tracking=statistics.median(math.dist(a,b)for a,b in zip(p,q))*1000
 metrics={'duration_s':duration,'samples':len(samples),'actual':actual,'command':command,'tracking_error_median_mm':tracking}
 if tracking>5:return result('tracking_error',True,metrics)
 guard_count=sum(bool(row.get('guard_intervened',False))for row in samples);metrics['guard_interventions']=guard_count
 if guard_count>=5 and actual['xy_span_mm']<10 and command['xy_span_mm']<10:return result('guard_blocked_without_progress',True,metrics)
 stall=all(s['xy_span_mm']<10 and s['z_travel_mm']>=30 and s['z_turns']>=2 for s in [actual,command])
 return result('vertical_loop'if stall else 'progress_or_other_motion',stall,metrics)
