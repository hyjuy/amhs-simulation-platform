"""Measured one-AGV Gazebo load/drive/unload using a simulated vacuum joint."""
import argparse
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as E
from industrial_handover import prepare, Kinematics
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"ros2_ws/src/amhs_simulator"))
from amhs_simulator.handover_validation import evaluate

def stop_process(process, delays=(8,5,2)):
    """Only use with children started in their own session."""
    try:
        for sig, delay in zip((signal.SIGINT,signal.SIGTERM,signal.SIGKILL),delays):
            try:
                os.killpg(process.pid,sig)
            except ProcessLookupError:
                break
            try:
                process.wait(timeout=delay)
                break
            except subprocess.TimeoutExpired:
                continue
    finally:
        # A GUI descendant can outlive the Gazebo launcher.
        try:
            os.killpg(process.pid,signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=delays[-1])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--gui", action="store_true")
    parser.add_argument("--wall-timeout", type=float, help="wall seconds; default 3600 with GUI, otherwise 900")
    args=parser.parse_args()
    wall_timeout=args.wall_timeout if args.wall_timeout is not None else (3600 if args.gui else 900)
    if not math.isfinite(wall_timeout) or wall_timeout<=0:
        parser.error("wall timeout must be positive and finite")
    output=args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    plan=prepare(ROOT,output)
    os.environ["GZ_PARTITION"]="amhs_handover_"+str(os.getpid())
    os.environ["ROS_DOMAIN_ID"]="86"
    os.environ["GZ_SIM_RESOURCE_PATH"]=str(ROOT/"sim/gazebo/models")
    os.environ["GZ_SIM_SYSTEM_PLUGIN_PATH"]=str(ROOT/"artifacts/grip-plugin-build")+os.pathsep+os.environ.get("GZ_SIM_SYSTEM_PLUGIN_PATH","")
    bridge=json.loads((output/"bridge.json").read_text())
    bridge.append(dict(ros_topic_name="/handover/poses",gz_topic_name="/model/parcel_30kg/pose",
                       ros_type_name="tf2_msgs/msg/TFMessage",gz_type_name="gz.msgs.Pose_V",direction="GZ_TO_ROS"))
    for model in ("agv_1","loading_arm","unloading_arm"):
        bridge.append(dict(ros_topic_name="/handover/poses",gz_topic_name="/model/"+model+"/pose",ros_type_name="tf2_msgs/msg/TFMessage",gz_type_name="gz.msgs.Pose_V",direction="GZ_TO_ROS"))
    (output/"bridge.json").write_text(json.dumps(bridge,indent=2))
    import rclpy
    from rclpy.node import Node
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.parameter import Parameter
    from rclpy.signals import SignalHandlerOptions
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import JointState
    from std_msgs.msg import Float64, Empty, String
    from geometry_msgs.msg import Twist
    from tf2_msgs.msg import TFMessage
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node=Node("industrial_handover_check",parameter_overrides=[Parameter("use_sim_time",value=True)])
    executor=SingleThreadedExecutor()
    executor.add_node(node)
    ik=Kinematics(ROOT)
    arms=("loading_arm","unloading_arm")
    joints,velocities,joint_times,poses,pose_times,grips,grip_times={},{},{},{},{},{},{}
    publishers,grip_publishers={},{}
    processes,logs,samples,trace=[],[],[],[]
    last_command={a:-1. for a in arms}
    bias={a:[0.]*6 for a in arms}
    phase_name="initializing"
    last_trace=-1.
    deadline=time.monotonic()+wall_timeout
    report=dict(status="FAIL",scope="simulated_vacuum_joint_physical_transport",cargo_kg=30,
                grasp_model=plan["grasp_model"],real_vacuum_or_friction_verified=False,wall_timeout_s=wall_timeout,
                six_agv_verified=False,arm_clear_scope="measured TCP clearance proxy, not full-link collision certification",phases=[],failures=[])
    def now():
        return node.get_clock().now().nanoseconds/1e9
    for arm in arms:
        def receive(message,arm=arm):
            joints[arm]=dict(zip(message.name,message.position))
            velocities[arm]=dict(zip(message.name,message.velocity))
            joint_times[arm]=time.monotonic()
        node.create_subscription(JointState,"/"+arm+"/joint_states",receive,qos_profile_sensor_data)
        def receive_grip(message,arm=arm):
            grips[arm]=message.data
            grip_times[arm]=time.monotonic()
        node.create_subscription(String,"/"+arm+"/grip/state",receive_grip,10)
        for i in range(1,7):
            publishers[arm,i]=node.create_publisher(Float64,f"/{arm}/joint_{i}/cmd_pos",10)
        for action in ("attach","detach"):
            grip_publishers[arm,action]=node.create_publisher(Empty,f"/{arm}/grip/{action}",10)
    drive=node.create_publisher(Twist,"/agv_1/cmd_vel",10)
    def receive_pose(message):
        for transform in message.transforms:
            name=transform.child_frame_id.rsplit("/",1)[-1]
            if name in ("agv_1","parcel_30kg"):
                p=transform.transform.translation
                q=transform.transform.rotation
                poses[name]=dict(position=[p.x,p.y,p.z],orientation=[q.x,q.y,q.z,q.w])
                pose_times[name]=time.monotonic()
    node.create_subscription(TFMessage,"/handover/poses",receive_pose,qos_profile_sensor_data)
    def measured_q(arm):
        return [joints[arm]["joint_"+str(i)] for i in range(1,7)]
    def tcp(arm):
        p=ik.forward(measured_q(arm))[:3,3]
        return [float(p[i])+plan["base_poses"][arm][i] for i in range(3)]
    def clear():
        a=poses["agv_1"]["position"]
        return all(tcp(arm)[2]>=1.25 or math.dist(tcp(arm)[:2],a[:2])>=1.0 for arm in arms)
    def ready():
        return (now()>0 and all(arm in joints and all("joint_"+str(i) in joints[arm] for i in range(1,7))
                and grips.get(arm) in ("attached","detached") for arm in arms)
                and all(n in poses for n in ("agv_1","parcel_30kg")))
    def record(name):
        return dict(name=name,time_s=now(),parcel_position=list(poses["parcel_30kg"]["position"]),
                    agv_position=list(poses["agv_1"]["position"]),
                    parcel_orientation=poses["parcel_30kg"]["orientation"],
                    attached={a:grips[a]=="attached" for a in arms},arm_clear=clear(),
                    measured_joints={a:measured_q(a) for a in arms},measured_tcp={a:tcp(a) for a in arms})
    def spin():
        nonlocal last_trace
        if time.monotonic()>deadline:
            raise TimeoutError("Handover exceeded wall timeout: "+str(wall_timeout))
        if any(p.poll() is not None for p in processes):
            raise RuntimeError("Gazebo or bridge exited: "+repr([p.poll() for p in processes]))
        executor.spin_once(timeout_sec=.02)
        if ready() and now()-last_trace>=.1:
            if any(time.monotonic()-pose_times[n]>2 for n in pose_times):
                raise TimeoutError("Stale world pose")
            if any(time.monotonic()-joint_times[a]>2 for a in arms):
                raise TimeoutError("Stale arm joint states")
            if any(time.monotonic()-grip_times[a]>2 for a in arms):
                raise TimeoutError("Stale grip status")
            row=record("transporting" if phase_name=="loaded_drive" else phase_name)
            trace.append(row)
            if phase_name=="loaded_drive":
                samples.append(row)
                if not row["arm_clear"] or any(row["attached"].values()):
                    raise AssertionError("Arm not clear or cargo still attached during departure")
                a=row["agv_position"]
                if math.dist(row["parcel_position"],[a[0],a[1],a[2]+.75])>.07:
                    raise AssertionError("Cargo lost during loaded driving")
            if row["parcel_position"][2]<.35:
                raise AssertionError("Cargo fell below support height")
            last_trace=now()
    def wait(condition, seconds=90):
        limit=now()+seconds
        while not condition():
            spin()
            if now()>limit:
                raise TimeoutError("Phase timed out: "+phase_name)
    def duration(seconds):
        end=now()+seconds
        wait(lambda:now()>=end,seconds+5)
    def checkpoint(name):
        if samples and now()<=samples[-1]["time_s"]:
            duration(.01)
        row=record(name)
        samples.append(row)
        report["phases"].append(row)
        (output/"progress.json").write_text(json.dumps(report,indent=2))
        print(json.dumps(dict(phase=name,time_s=now(),parcel=row["parcel_position"])),flush=True)
    def publish_q(arm,q,force=False):
        if not force and now()-last_command[arm]<.05:
            return
        last_command[arm]=now()
        for i,value in enumerate(q,1):
            publishers[arm,i].publish(Float64(data=float(value)))
    def move(phase):
        arm=phase["arm"]
        initial=measured_q(arm)
        target=phase["joints"]
        start=now()
        travel=max(2.,max(abs(a-b) for a,b in zip(initial,target))/.20)
        while now()-start<travel:
            fraction=min(1.,max(0.,(now()-start)/travel))
            f=(1-math.cos(math.pi*fraction))/2
            publish_q(arm,[a+(b-a)*f+c for a,b,c in zip(initial,target,bias[arm])])
            spin()
        publish_q(arm,[a+b for a,b in zip(target,bias[arm])],force=True)
        stable=[None]
        corrected=[now()]
        def settled():
            dt=now()-corrected[0]
            if dt>=.05:
                bias[arm]=[max(-.08,min(.08,b+.5*(desired-actual)*dt))
                           for b,desired,actual in zip(bias[arm],target,measured_q(arm))]
                command=[max(float(lo)+.001,min(float(hi)-.001,q+b))
                         for q,b,lo,hi in zip(target,bias[arm],ik.lower,ik.upper)]
                publish_q(arm,command)
                corrected[0]=now()
            good=(max(abs(a-b) for a,b in zip(measured_q(arm),target))<.02
                  and max(abs(velocities[arm].get("joint_"+str(i),math.inf)) for i in range(1,7))<.025
                  and math.dist(tcp(arm),phase["tcp_target"])<.02)
            if not good:
                stable[0]=None
            elif stable[0] is None:
                stable[0]=now()
            return stable[0] is not None and now()-stable[0]>=.6
        wait(settled,60)
        if phase["expected_attached"] and grips[arm]!="attached":
            raise AssertionError("Lost grasp during "+phase["name"])
    def change_grip(phase):
        arm=phase["arm"]
        p=poses["parcel_30kg"]["position"]
        if math.dist(p,phase["target_parcel"])>.05:
            raise AssertionError("Parcel outside transfer target: "+repr(p))
        if phase["kind"]=="attach":
            if math.dist(tcp(arm),[p[0],p[1],p[2]+.15])>.02:
                raise AssertionError("Gripper has not reached parcel top: "+repr(tcp(arm)))
            if any(grips[a]=="attached" for a in arms):
                raise AssertionError("Another arm already holds cargo")
        publisher=grip_publishers[arm,phase["kind"]]
        wait(lambda:publisher.get_subscription_count()>0)
        publisher.publish(Empty())
        expected="attached" if phase["kind"]=="attach" else "detached"
        wait(lambda:grips.get(arm)==expected,10)
        duration(1)
        if phase["kind"]=="detach":
            p=poses["parcel_30kg"]["position"]
            if math.dist(p,phase["target_parcel"])>.04:
                raise AssertionError("Cargo did not settle on receiving support: "+repr(p))
    def transport(phase):
        wait(lambda:drive.get_subscription_count()>0)
        limit=now()+100
        last_drive=-1.
        while True:
            a=poses["agv_1"]["position"]
            dx,dy=phase["target_xy"][0]-a[0],phase["target_xy"][1]-a[1]
            if math.hypot(dx,dy)<.015:
                break
            q=poses["agv_1"]["orientation"]
            yaw=math.atan2(2*(q[3]*q[2]+q[0]*q[1]),1-2*(q[1]**2+q[2]**2))
            error=(math.atan2(dy,dx)-yaw+math.pi)%(2*math.pi)-math.pi
            command=Twist()
            command.linear.x=min(.15,.6*math.hypot(dx,dy))*max(0,math.cos(error))
            command.angular.z=max(-.2,min(.2,error))
            if now()-last_drive>=.05:
                drive.publish(command)
                last_drive=now()
            spin()
            if now()>limit:
                raise TimeoutError("Loaded drive timeout")
        drive.publish(Twist())
        duration(2)
    try:
        for name,command in (
                ("gazebo",["gz","sim","-r"]+([] if args.gui else ["-s"])+["--gui-config",str(output/"review.config"),str(output/"world.sdf")]),
                ("bridge",["ros2","run","ros_gz_bridge","parameter_bridge","--ros-args","-p","config_file:="+str(output/"bridge.json")])):
            log=(output/(name+".log")).open("x")
            logs.append(log)
            processes.append(subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,start_new_session=True))
        wait(ready)
        wait(lambda:all(p.get_subscription_count() for p in publishers.values()))
        duration(1)
        checkpoint("baseline")
        aliases={"loading_lift":"loaded_lift","loading_clear":"loaded_on_agv",
                 "loaded_drive":"transported","unloading_lift":"unloaded_lift",
                 "unloading_release":"unloaded_on_table","unloading_clear":"complete"}
        for phase in plan["phases"]:
            phase_name=phase["name"]
            print("START "+phase_name,flush=True)
            if phase["kind"]=="arm": move(phase)
            elif phase["kind"] in ("attach","detach"): change_grip(phase)
            elif phase["kind"]=="drive": transport(phase)
            else: raise ValueError("Unknown phase")
            if phase_name in aliases:
                checkpoint(aliases[phase_name])
        targets={"pickup":[1.5,-1,.75],"dropoff":[7.5,-1,.75]}
        report.update(evaluate(samples,targets))
    except (Exception, KeyboardInterrupt) as error:
        report["failures"].append(type(error).__name__+": "+str(error))
        if ready(): report["failure_measurement"]=record(phase_name)
        print(report["failures"][-1],flush=True)
    finally:
        drive.publish(Twist())
        # Persist physical evidence before attempting GUI/process cleanup.
        (output/"samples.json").write_text(json.dumps(samples,indent=2))
        (output/"trace.json").write_text(json.dumps(trace,indent=2))
        (output/"check.json").write_text(json.dumps(report,indent=2)+"\n")
        report["cleanup_errors"]=[]
        for process in reversed(processes):
            try:
                stop_process(process)
            except Exception as error:
                report["cleanup_errors"].append(type(error).__name__+": "+str(error))
        if report["cleanup_errors"]:
            report["motion_status"]=report["status"]
            report["status"]="FAIL"
        for log in logs: log.close()
        (output/"samples.json").write_text(json.dumps(samples,indent=2))
        (output/"trace.json").write_text(json.dumps(trace,indent=2))
        (output/"check.json").write_text(json.dumps(report,indent=2)+"\n")
        executor.shutdown()
        node.destroy_node()
        rclpy.try_shutdown()
    print(json.dumps(dict(status=report["status"],failures=report["failures"])),flush=True)
    return 0 if report["status"]=="PASS" else 1

if __name__=="__main__":
    raise SystemExit(main())
