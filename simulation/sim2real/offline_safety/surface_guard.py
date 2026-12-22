
"""Offline geometry prototype. No robot I/O."""
import numpy as np,cv2
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
class SurfaceGuard:
 def __init__(self,triangles,normals,names,clearance_m=.005,block_height_m=.04):
  self.triangles=np.asarray(triangles,float);self.normals=np.asarray(normals,float);self.names=list(names);self.clearance=clearance_m;self.height=block_height_m
 @classmethod
 def from_model(cls,m,data):
  import mujoco
  triangles=[];normals=[];names=[];origin=data.site('tcp').xpos.copy()
  signs=np.array([[x,y,z]for x in [-1,1]for y in [-1,1]for z in [-1,1]],float)
  for gid in range(m.ngeom):
   name=m.geom(gid).name
   if not name.startswith('gripper_')or not m.geom_contype[gid]:continue
   if m.geom_type[gid]==mujoco.mjtGeom.mjGEOM_MESH:
    mesh=int(m.geom_dataid[gid]);adr=int(m.mesh_vertadr[mesh]);n=int(m.mesh_vertnum[mesh]);v=m.mesh_vert[adr:adr+n].astype(float)
   elif m.geom_type[gid]==mujoco.mjtGeom.mjGEOM_BOX:v=signs*m.geom_size[gid]
   else:raise ValueError('Unsupported gripper collision shape '+name)
   v=v@data.geom_xmat[gid].reshape(3,3).T+data.geom_xpos[gid]-origin
   hull=ConvexHull(v)
   for face,equation in zip(hull.simplices,hull.equations):triangles.append(v[face]);normals.append(equation[:3]);names.append(name)
  if not triangles:raise ValueError('Empty gripper model')
  return cls(triangles,normals,names,block_height_m=float(m.geom_size[m.geom('block_bar').id,2]*2))
 def risky(self,tcp,block_position,block_quaternion_wxyz):
  pose=np.r_[tcp,block_position,block_quaternion_wxyz]
  if not np.isfinite(pose).all()or np.linalg.norm(block_quaternion_wxyz)<.9:return True,{'reason':'invalid pose'}
  quat=np.asarray(block_quaternion_wxyz);rot=Rotation.from_quat(quat[[1,2,3,0]]).as_matrix()
  vertices=(self.triangles+np.asarray(tcp)-np.asarray(block_position))@rot
  normals=self.normals@rot;z=vertices[:,:,2];top=self.height/2
  candidate=(normals[:,2]<-.7)&(z.max(1)>=top-1e-7)&(z.min(1)<=top+self.clearance+1e-7)
  for box in [(-.1,.1,-.025,.025),(-.025,.025,.025,.175)]:
   x0,x1,y0,y1=box
   ids=np.flatnonzero(candidate&(vertices[:,:,0].max(1)>x0)&(vertices[:,:,0].min(1)<x1)&(vertices[:,:,1].max(1)>y0)&(vertices[:,:,1].min(1)<y1))
   rect=np.array([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],np.float32)
   for idx in ids:
    triangle=vertices[idx];area,polygon=cv2.intersectConvexConvex(triangle[:,:2].astype(np.float32),rect)
    if area<=1e-10 or polygon is None:continue
    xy=polygon.reshape(-1,2);normal=normals[idx];constant=-float(normal@triangle[0]);heights=-(xy@normal[:2]+constant)/normal[2]
    if heights.max()>=top-1e-7 and heights.min()<=top+self.clearance+1e-7:
     return True,{'geom':self.names[idx],'surface_normal_block':normal.tolist(),'projected_overlap_mm2':float(area*1e6),'surface_height_above_top_mm':[float((heights.min()-top)*1000),float((heights.max()-top)*1000)],'reason':'downward-facing gripper surface overlaps top clearance'}
  return False,{}


 def filter_target(self,old,target,block_position,block_quaternion_wxyz):
  old=np.asarray(old,float);target=np.asarray(target,float)
  if not np.isfinite(old).all():raise ValueError('Invalid previous target')
  if not np.isfinite(target).all():return old.copy(),{'intervened':True,'reason':'invalid requested target'}
  if not hasattr(self,'_physical_guard'):
   self._physical_guard=SurfaceGuard(self.triangles,self.normals,self.names,clearance_m=.0005,block_height_m=self.height)
  physical=self._physical_guard
  if target[2]>old[2]+1e-12:return target.copy(),{'intervened':False,'reason':'upward escape'}
  def sweep(end,guard):
   n=max(1,int(np.ceil(np.linalg.norm(end-old)/.001)))
   for alpha in np.linspace(0,1,n+1)[1:]:
    point=old+alpha*(end-old);risk,detail=guard.risky(point,block_position,block_quaternion_wxyz)
    if risk:return True,detail|{'unsafe_tcp':point.tolist()}
   return False,{}
  descent=target[2]<old[2]-1e-12
  risk,detail=sweep(target,self if descent else physical)
  if not risk:return target.copy(),{'intervened':False}
  horizontal=target.copy();horizontal[2]=old[2]
  lateral_risk,lateral_detail=sweep(horizontal,physical)
  if lateral_risk:return old.copy(),{'intervened':True,'reason':'hold motion: top collision in horizontal path','surface_detail':detail,'lateral_detail':lateral_detail}
  return horizontal,{'intervened':True,'reason':'hold Z; preserve safe XY','surface_detail':detail}
