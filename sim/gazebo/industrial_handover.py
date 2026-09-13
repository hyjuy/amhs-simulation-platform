"""Industrial cell geometry and numerical IK; simulated fixed-joint vacuum tool.

No suction seal, friction-grasp certification or payload rating is inferred.
"""
import copy
import json
import math
from pathlib import Path
import xml.etree.ElementTree as E
import numpy as np
from check_industrial_arm import prepare as prepare_arm, put

def transform(values):
    x,y,z,r,p,w = values
    cr,sr,cp,sp,cw,sw = math.cos(r),math.sin(r),math.cos(p),math.sin(p),math.cos(w),math.sin(w)
    out=np.eye(4)
    out[:3,:3]=[[cw*cp,cw*sp*sr-sw*cr,cw*sp*cr+sw*sr],
                [sw*cp,sw*sp*sr+cw*cr,sw*sp*cr-cw*sr],[-sp,cp*sr,cp*cr]]
    out[:3,3]=[x,y,z]
    return out

class Kinematics:
    def __init__(self, root):
        model=E.parse(Path(root)/"sim/gazebo/models/kuka_kr50_r2100/model.sdf").getroot().find("model")
        joints=[model.find(f"joint[@name='joint_{i}']") for i in range(1,7)]
        self.origins=[transform(list(map(float,j.findtext("pose").split()))) for j in joints]
        self.lower=np.array([float(j.findtext("axis/limit/lower")) for j in joints])
        self.upper=np.array([float(j.findtext("axis/limit/upper")) for j in joints])
        self.tool=transform([0,0,-.036,math.pi,0,math.pi])@transform([0,0,.12,0,0,0])
    def forward(self,q):
        result=np.eye(4)
        for origin,angle in zip(self.origins,q):
            result=result@origin@transform([0,0,0,0,0,float(angle)])
        return result@self.tool
    def solve(self,position,seed=None):
        goal=np.array(position,dtype=float)
        rotation=np.diag([1.,-1.,-1.])
        def residual(q):
            t=self.forward(q)
            # Full matrix orientation residual avoids the 180-degree cross-product zero.
            return np.r_[t[:3,3]-goal,.35*(t[:3,:3]-rotation).ravel()]
        rng=np.random.default_rng(7)
        seeds=[np.array(seed if seed is not None else [0,-.7,1,0,1,0],dtype=float)]
        seeds += [rng.uniform(self.lower*.8,self.upper*.8) for _ in range(32)]
        for q in seeds:
            for _ in range(180):
                error=residual(q)
                if np.linalg.norm(error)<.0002:
                    return q.tolist()
                jac=np.column_stack([(residual(q+np.eye(6)[i]*1e-5)-error)/1e-5 for i in range(6)])
                delta=np.linalg.solve(jac.T@jac+np.eye(6)*.0005,-jac.T@error)
                q=np.clip(q+delta*min(1.,.18/max(np.max(np.abs(delta)),1e-9)),self.lower+.001,self.upper-.001)
        raise ValueError(f"IK failed for TCP {position}")

def prepare(root,output):
    root,output=Path(root),Path(output)
    prepare_arm(root,output)
    tree=E.parse(output/"world.sdf"); world=tree.getroot().find("world")
    # This is an isolated cell: the vehicle drives along +X between arm stations.
    plan=dict(world_name=world.get("name"),base_poses={"loading_arm":[0,0,.6,0,0,0],"unloading_arm":[6,0,.6,0,0,0]},
              tcp_offset=[0,0,.12],tool_link="suction_tool",cargo_kg=30,
              grasp_model="commanded fixed-joint vacuum surrogate; no seal or friction validation", phases=[])
    bridge=json.loads((output/"bridge.json").read_text())
    ik=Kinematics(root)
    seeds={}
    for arm in ("loading_arm","unloading_arm"):
        model=world.find(f"model[@name='{arm}']")
        joint=put(model,"joint",name="suction_mount",type="fixed")
        put(joint,"parent","link_6"); put(joint,"child","suction_tool")
        put(joint,"pose","0 0 -.036 3.141592653589793 0 3.141592653589793",relative_to="link_6")
        link=put(model,"link",name="suction_tool")
        put(link,"pose","0 0 0 0 0 0",relative_to="suction_mount")
        inertial=put(link,"inertial"); put(inertial,"pose","0 0 .06 0 0 0");put(inertial,"mass",3)
        inertia=put(inertial,"inertia")
        for tag,val in (("ixx",.012),("iyy",.012),("izz",.016),("ixy",0),("ixz",0),("iyz",0)):put(inertia,tag,val)
        # A .20m square tool, underside is the contact TCP, flange-to-TCP .12m.
        for tag in ("collision","visual"):
            shape=put(link,tag,name="suction_plate_"+tag);put(shape,"pose","0 0 .10 0 0 0")
            put(put(put(shape,"geometry"),"box"),"size",".20 .20 .04")
            if tag=="visual":
                put(put(shape,"material"),"diffuse",".15 .2 .25 1")
        plugin=put(model,"plugin",filename="libamhs_grip.so",name="amhs::Grip")
        for tag,value in (("parent_link","suction_tool"),("child_model","parcel_30kg"),("child_link","box_link_0"),("topic","/"+arm+"/grip")):put(plugin,tag,value)
        pose=put(model,"plugin",filename="gz-sim-pose-publisher-system",name="gz::sim::systems::PosePublisher")
        for tag,value in (("publish_link_pose","true"),("publish_model_pose","true"),("use_pose_vector_msg","true"),("update_frequency","30")):put(pose,tag,value)
        for action in ("attach","detach"):
            topic=f"/{arm}/grip/{action}"
            bridge.append(dict(ros_topic_name=topic,gz_topic_name=topic,ros_type_name="std_msgs/msg/Empty",gz_type_name="gz.msgs.Empty",direction="ROS_TO_GZ"))
        topic=f"/{arm}/grip/state"
        bridge.append(dict(ros_topic_name=topic,gz_topic_name=topic,ros_type_name="std_msgs/msg/String",gz_type_name="gz.msgs.StringMsg",direction="GZ_TO_ROS"))
    for name in ("agv_1", "parcel_30kg"):
        model=world.find(f"model[@name='{name}']")
        pose=put(model,"plugin",filename="gz-sim-pose-publisher-system",name="gz::sim::systems::PosePublisher")
        for tag,value in (("publish_link_pose","true"),("publish_model_pose","true"),("use_pose_vector_msg","true"),("update_frequency","30")):
            put(pose,tag,value)
    bridge.append(dict(ros_topic_name="/agv_1/cmd_vel",gz_topic_name="/agv_1/cmd_vel",ros_type_name="geometry_msgs/msg/Twist",gz_type_name="gz.msgs.Twist",direction="ROS_TO_GZ"))
    def arm_step(name,arm,pos,support,attached,clear=False):
        local=np.array(pos)-np.array(plan["base_poses"][arm][:3])
        q=ik.solve(local,seeds.get(arm));seeds[arm]=q
        plan["phases"].append(dict(name=name,kind="arm",arm=arm,joints=q,tcp_target=pos,
            expected_support=support,expected_attached=attached,arm_clear=clear))
    def grip(name,arm,attached,pos,support):
        plan["phases"].append(dict(name=name,kind="attach" if attached else "detach",arm=arm,target_parcel=pos,
            expected_support=support,expected_attached=attached))
    arm_step("loading_approach","loading_arm",[1.5,-1,1.3],"pickup_table",False)
    arm_step("loading_contact","loading_arm",[1.5,-1,.905],"pickup_table",False)
    grip("loading_grasp","loading_arm",True,[1.5,-1,.75],"loading_gripper")
    arm_step("loading_lift","loading_arm",[1.5,-1,1.35],"loading_gripper",True)
    arm_step("loading_over_agv","loading_arm",[1.5,1,1.35],"loading_gripper",True)
    arm_step("loading_lower","loading_arm",[1.5,1,.915],"loading_gripper",True)
    grip("loading_release","loading_arm",False,[1.5,1,.75],"agv_1")
    arm_step("loading_clear","loading_arm",[1.5,1,1.5],"agv_1",False,True)
    plan["phases"].append(dict(name="loaded_drive",kind="drive",target_xy=[7.5,1],target_yaw=0,
        target_parcel=[7.5,1,.75],expected_support="agv_1",expected_attached=False))
    arm_step("unloading_approach","unloading_arm",[7.5,1,1.3],"agv_1",False)
    arm_step("unloading_contact","unloading_arm",[7.5,1,.905],"agv_1",False)
    grip("unloading_grasp","unloading_arm",True,[7.5,1,.75],"unloading_gripper")
    arm_step("unloading_lift","unloading_arm",[7.5,1,1.35],"unloading_gripper",True)
    arm_step("unloading_over_table","unloading_arm",[7.5,-1,1.35],"unloading_gripper",True)
    arm_step("unloading_lower","unloading_arm",[7.5,-1,.915],"unloading_gripper",True)
    grip("unloading_release","unloading_arm",False,[7.5,-1,.75],"dropoff_table")
    arm_step("unloading_clear","unloading_arm",[7.5,-1,1.5],"dropoff_table",False,True)
    E.indent(tree); tree.write(output/"world.sdf",encoding="utf-8",xml_declaration=True)
    (output/"bridge.json").write_text(json.dumps(bridge,indent=2)+"\n")
    (output/"plan.json").write_text(json.dumps(plan,indent=2)+"\n")
    return plan
