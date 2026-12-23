"""Build the fixed Push-T scene: official ur_description UR5 (CB-Series) with a closed Robotiq 2F-85."""

import importlib.util
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import numpy as np

from block_geometry import to_world

CONFIG_PATH = Path(__file__).with_name("fixed_scene.json")
JOINT_NAMES = [
    "shoulder_pan_joint",
    "shoulder_lift_joint",
    "elbow_joint",
    "wrist_1_joint",
    "wrist_2_joint",
    "wrist_3_joint",
]
# Rotation of pi about world x: tool z points down at the table, tool y along world -y.
TOOL_DOWN_WXYZ = [0.0, 1.0, 0.0, 0.0]


def load_config(path=CONFIG_PATH):
    return json.loads(Path(path).read_text())


def expand_urdf(robot):
    """Run the official xacro with the system ROS environment, not the conda one."""
    script = 'source "$1" && exec xacro "$2/urdf/ur.urdf.xacro" "ur_type:=$3" name:=ur'
    return subprocess.run(
        ["/bin/bash", "-c", script, "bash", robot["ros_setup"], robot["description_share"], robot["ur_type"]],
        env={"PATH": "/usr/bin:/bin"},
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    ).stdout


def closed_gripper_spec(gripper):
    """robosuite's 2F-85 with the finger linkage frozen in the closed pose.

    The real gripper's worm drive holds the fingers when closed, so it is one rigid body here.
    """
    package = importlib.util.find_spec("robosuite").submodule_search_locations[0]
    path = Path(package) / gripper["robosuite_model"]
    root = ET.parse(path).getroot()
    for tag in ("tendon", "actuator", "sensor"):
        root.remove(root.find(tag))
    meshes = {}
    for mesh in list(root.iter("mesh")):
        if mesh.get("name") in meshes:  # robosuite lists the base mesh twice
            root.find("asset").remove(mesh)
            continue
        meshes[mesh.get("name")] = mesh
        mesh.set("file", str(path.parent / mesh.get("file")))

    angle = gripper["finger_angle_rad"]
    hand = root.find("worldbody/body")
    for body in hand.iter("body"):
        for child in list(body):
            if child.tag in ("joint", "site"):
                body.remove(child)
            elif child.tag == "inertial":
                body.remove(child)
            elif child.tag == "geom":
                child.set("mass", "0")
                if child.get("name").endswith("_collision"):
                    child.set("group", "3")  # collision shapes are not rendered; the visual meshes are
                    child.attrib.pop("solref", None)
        name = body.get("name")
        if name == "eef" or body is hand:
            continue
        # Knuckles turn by the finger angle; the inner fingers turn back and stay parallel.
        turn = -angle if name.endswith("inner_finger") else angle
        quat = np.empty(4)
        rest = np.array(body.get("quat", "1 0 0 0").split(), dtype=float)
        mujoco.mju_mulQuat(quat, rest, np.array([np.cos(turn / 2), np.sin(turn / 2), 0, 0]))
        body.set("quat", " ".join(map(repr, quat.tolist())))
    hand.remove(hand.find("body[@name='eef']"))
    # Mass, centre of mass and inertia (coupling included) from the Robotiq manual, section 5.2.3.
    # The manual gives the inertia for open fingers. The fingers of this model move along its y axis.
    inertia = gripper["inertia_kgm2"]
    axes = [inertia[k] for k in ("finger_width_axis", "finger_motion_axis", "approach_axis")]
    com = gripper["com_from_flange_m"] - gripper["coupling_thickness_m"]
    ET.SubElement(
        hand,
        "inertial",
        pos=f"0 0 {com!r}",
        mass=repr(gripper["mass_kg"]),
        diaginertia=" ".join(map(repr, axes)),
    )
    return mujoco.MjSpec.from_string(ET.tostring(root, encoding="unicode"))


def look_at(position, target, up):
    """Quaternion of a MuJoCo camera (looks along -z, +y up) in its parent frame."""
    z = np.subtract(position, target).astype(float)
    z /= np.linalg.norm(z)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    quat = np.empty(4)
    mujoco.mju_mat2Quat(quat, np.column_stack([x, np.cross(z, x), z]).ravel())
    return quat


def block_boxes(block):
    """(name, position, half size) in the block frame: origin at the bar centre, stem along +y."""
    (bar_x, bar_y), (stem_x, stem_y), height = block["bar_size_m"], block["stem_size_m"], block["height_m"]
    return [
        ("bar", [0, 0, 0], [bar_x / 2, bar_y / 2, height / 2]),
        ("stem", [0, (bar_y + stem_y) / 2, 0], [stem_x / 2, stem_y / 2, height / 2]),
    ]


def block_start_position(config):
    return [*config["block"]["initial_bar_center_xy_m"], config["table"]["top_z_m"] + config["block"]["height_m"] / 2]


def goal_quaternion(config):
    half = config["goal"].get("yaw_rad", 0.0) / 2
    return [float(np.cos(half)), 0.0, 0.0, float(np.sin(half))]


def goal_position(config):
    return [*config["goal"]["bar_center_xy_m"], config["table"]["top_z_m"] + config["block"]["height_m"] / 2]


def build_spec(config):
    robot, gripper, table, block = (config[k] for k in ("robot", "gripper", "table", "block"))
    urdf = expand_urdf(robot).replace("package://ur_description/", robot["description_share"] + "/")
    # The .dae visuals are unreadable for MuJoCo and are dropped; the official collision STLs
    # serve for both contact and rendering. Fixed links (tool0) are kept as bodies.
    compiler = '<mujoco><compiler strippath="false" discardvisual="true" fusestatic="false"/></mujoco>'
    spec = mujoco.MjSpec.from_string(urdf.replace("</robot>", compiler + "</robot>"))
    spec.compiler.discardvisual = False  # otherwise compiling would also drop the goal marker
    spec.modelname = "ur5_push_t"
    spec.option.timestep = config["timestep_s"]
    spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.visual.global_.offwidth = config["image_size"]["width"]
    spec.visual.global_.offheight = config["image_size"]["height"]

    for body in spec.bodies:
        for geom in body.geoms:
            geom.name = f"{body.name}_collision"
            geom.rgba = [0.72, 0.76, 0.8, 1]
        if body.name != "world":
            body.gravcomp = 1  # like the UR controller, which compensates gravity itself
    # These two links share the shoulder bearing; MuJoCo only skips parent-child pairs
    # automatically when the parent can move.
    spec.add_exclude(bodyname1="base_link_inertia", bodyname2="shoulder_link")

    for name, kp in zip(JOINT_NAMES, robot["actuator_kp"]):
        joint = spec.joint(name)
        joint.armature = robot["joint_armature"]
        actuator = spec.add_actuator(name=name, target=name, trntype=mujoco.mjtTrn.mjTRN_JOINT)
        actuator.set_to_position(kp=kp, dampratio=1)

    tool0 = spec.body("tool0")
    yaw = np.deg2rad(gripper["yaw_in_tool0_deg"]) / 2
    coupling = gripper["coupling_thickness_m"]  # real TCP offset minus the model's closed finger length
    tool0.add_geom(
        name="coupling_visual",
        type=mujoco.mjtGeom.mjGEOM_CYLINDER,
        pos=[0, 0, coupling / 2],
        size=[0.0375, coupling / 2, 0],
        mass=0,
        contype=0,
        conaffinity=0,
        rgba=[0.1, 0.1, 0.1, 1],
    )
    mount = tool0.add_frame(pos=[0, 0, coupling], quat=[np.cos(yaw), 0, 0, np.sin(yaw)])
    spec.attach(closed_gripper_spec(gripper), prefix="gripper_", frame=mount)
    for body in spec.bodies:
        if body.name.startswith("gripper_"):
            body.gravcomp = 1
    tool0.add_site(name="tcp", pos=[0, 0, gripper["tcp_from_flange_m"]], size=[0.002, 0, 0], group=4)

    world = spec.worldbody
    half = table["half_size_m"]
    world.add_geom(
        name="table_top",
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[*table["center_xy_m"], table["top_z_m"] - half[2]],
        size=half,
        friction=table["friction"],
        rgba=[0.55, 0.5, 0.42, 1],
    )
    # Light from the front, so that the arm's shadow falls behind the contact area.
    world.add_light(pos=[1.4, -0.9, 1.4], dir=[-0.9, 0.8, -1.4], diffuse=[0.5, 0.5, 0.5])
    spec.visual.headlight.ambient = [0.35, 0.35, 0.35]

    body = world.add_body(name="block", pos=block_start_position(config))
    body.add_freejoint(name="block_free")
    goal_z = table["top_z_m"] + 0.0005
    for name, position, size in block_boxes(block):
        area = size[0] * size[1]
        total = block["bar_size_m"][0] * block["bar_size_m"][1] + block["stem_size_m"][0] * block["stem_size_m"][1]
        body.add_geom(
            name=f"block_{name}",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            pos=position,
            size=size,
            mass=block["mass_kg"] * 4 * area / total,
            friction=block["friction"],
            rgba=[0.82, 0.24, 0.18, 1],
        )
        goal_xy = to_world(position[:2], [*config["goal"]["bar_center_xy_m"], config["goal"].get("yaw_rad", 0.0)])
        world.add_geom(
            name=f"goal_{name}",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            pos=[*goal_xy, goal_z],
            quat=goal_quaternion(config),
            size=[size[0], size[1], 0.0005],
            contype=0,
            conaffinity=0,
            rgba=[0.2, 0.75, 0.35, 1],
        )

    for name, parent in (("scene", world), ("wrist", tool0)):
        camera = config["cameras"][name]
        parent.add_camera(
            name=name,
            pos=camera["position_m"],
            quat=look_at(camera["position_m"], camera["target_m"], camera["up"]),
            fovy=camera["fovy_deg"],
        )
    return spec


def geom_groups(model):
    """Every colliding geom by role. Only the closed fingers ("tool") may touch the block."""
    groups = {"tool": [], "gripper_body": [], "table": [], "block": [], "arm": []}
    for i in range(model.ngeom):
        name = model.geom(i).name
        if not model.geom(i).contype[0]:
            continue
        if name.startswith("gripper_"):
            finger = any(part in name for part in ("inner_finger", "fingertip", "fingerpad"))
            groups["tool" if finger else "gripper_body"].append(name)
        else:
            groups[{"table_top": "table", "block_bar": "block", "block_stem": "block"}.get(name, "arm")].append(name)
    return groups
