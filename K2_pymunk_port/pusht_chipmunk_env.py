"""Exact Chipmunk2D (libchipmunk.so.7) Push-T environment matching huggingface/gym-pusht.

Parameters matched 1:1 to gym_pusht/envs/pusht.py (PushT-v0):
  - Arena: 512 x 512 px, boundary walls (5,5)-(506,506), radius 2
  - Space damping: 0.0 (quasi-static planar pushing; configurable for shift tests)
  - Pusher: kinematic circle, radius 15, PD control k_p=100, k_v=20, dt=0.01, control_hz=10 (10 substeps/action)
  - Block: T-shape (scale=30, length=4), crossbar [-60,60]x[0,30], stem [-15,15]x[30,120],
           mass=1, inertia=inertia1+inertia2, CoG=(0, 45), friction=1.0
  - Goal pose: [256.0, 256.0, pi/4]
  - Evaluation: exact Shapely polygon union/intersection coverage, strict success > 0.95, max 300 steps
  - Agent observation: strictly [agent_x, agent_y, block_x, block_y, block_angle] — NO wrench sensor,
    NO contact point/normal sensor, NO polygon/coverage oracle.
"""

import ctypes
import math
import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union


class cpVect(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


class cpTransform(ctypes.Structure):
    _fields_ = [
        ("a", ctypes.c_double), ("b", ctypes.c_double),
        ("c", ctypes.c_double), ("d", ctypes.c_double),
        ("tx", ctypes.c_double), ("ty", ctypes.c_double),
    ]


_LIB = ctypes.CDLL("libchipmunk.so.7")
_CP_PTR = ctypes.c_void_p
_CP_FLOAT = ctypes.c_double

# Bind required Chipmunk2D 7.0.3 functions
_LIB.cpSpaceNew.argtypes = []
_LIB.cpSpaceNew.restype = _CP_PTR
_LIB.cpSpaceFree.argtypes = [_CP_PTR]
_LIB.cpSpaceFree.restype = None
_LIB.cpSpaceSetGravity.argtypes = [_CP_PTR, cpVect]
_LIB.cpSpaceSetGravity.restype = None
_LIB.cpSpaceSetDamping.argtypes = [_CP_PTR, _CP_FLOAT]
_LIB.cpSpaceSetDamping.restype = None
_LIB.cpSpaceGetStaticBody.argtypes = [_CP_PTR]
_LIB.cpSpaceGetStaticBody.restype = _CP_PTR
_LIB.cpSpaceAddBody.argtypes = [_CP_PTR, _CP_PTR]
_LIB.cpSpaceAddBody.restype = _CP_PTR
_LIB.cpSpaceAddShape.argtypes = [_CP_PTR, _CP_PTR]
_LIB.cpSpaceAddShape.restype = _CP_PTR
_LIB.cpSpaceStep.argtypes = [_CP_PTR, _CP_FLOAT]
_LIB.cpSpaceStep.restype = None

_LIB.cpBodyNew.argtypes = [_CP_FLOAT, _CP_FLOAT]
_LIB.cpBodyNew.restype = _CP_PTR
_LIB.cpBodyNewKinematic.argtypes = []
_LIB.cpBodyNewKinematic.restype = _CP_PTR
_LIB.cpBodyFree.argtypes = [_CP_PTR]
_LIB.cpBodyFree.restype = None
_LIB.cpBodySetPosition.argtypes = [_CP_PTR, cpVect]
_LIB.cpBodySetPosition.restype = None
_LIB.cpBodyGetPosition.argtypes = [_CP_PTR]
_LIB.cpBodyGetPosition.restype = cpVect
_LIB.cpBodySetAngle.argtypes = [_CP_PTR, _CP_FLOAT]
_LIB.cpBodySetAngle.restype = None
_LIB.cpBodyGetAngle.argtypes = [_CP_PTR]
_LIB.cpBodyGetAngle.restype = _CP_FLOAT
_LIB.cpBodySetVelocity.argtypes = [_CP_PTR, cpVect]
_LIB.cpBodySetVelocity.restype = None
_LIB.cpBodyGetVelocity.argtypes = [_CP_PTR]
_LIB.cpBodyGetVelocity.restype = cpVect
_LIB.cpBodySetCenterOfGravity.argtypes = [_CP_PTR, cpVect]
_LIB.cpBodySetCenterOfGravity.restype = None
_LIB.cpBodyGetCenterOfGravity.argtypes = [_CP_PTR]
_LIB.cpBodyGetCenterOfGravity.restype = cpVect
_LIB.cpBodyLocalToWorld.argtypes = [_CP_PTR, cpVect]
_LIB.cpBodyLocalToWorld.restype = cpVect

_LIB.cpSegmentShapeNew.argtypes = [_CP_PTR, cpVect, cpVect, _CP_FLOAT]
_LIB.cpSegmentShapeNew.restype = _CP_PTR
_LIB.cpCircleShapeNew.argtypes = [_CP_PTR, _CP_FLOAT, cpVect]
_LIB.cpCircleShapeNew.restype = _CP_PTR
_LIB.cpPolyShapeNew.argtypes = [_CP_PTR, ctypes.c_int, ctypes.POINTER(cpVect), cpTransform, _CP_FLOAT]
_LIB.cpPolyShapeNew.restype = _CP_PTR
_LIB.cpShapeSetFriction.argtypes = [_CP_PTR, _CP_FLOAT]
_LIB.cpShapeSetFriction.restype = None
_LIB.cpShapeFree.argtypes = [_CP_PTR]
_LIB.cpShapeFree.restype = None

_LIB.cpMomentForPoly.argtypes = [_CP_FLOAT, ctypes.c_int, ctypes.POINTER(cpVect), cpVect, _CP_FLOAT]
_LIB.cpMomentForPoly.restype = _CP_FLOAT
_LIB.cpCentroidForPoly.argtypes = [ctypes.c_int, ctypes.POINTER(cpVect)]
_LIB.cpCentroidForPoly.restype = cpVect

_CP_TRANSFORM_IDENTITY = cpTransform(1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def _make_cpv_array(pts):
    arr = (cpVect * len(pts))()
    for i, (x, y) in enumerate(pts):
        arr[i] = cpVect(float(x), float(y))
    return arr


# Exact gym-pusht T-block local vertices (scale=30, length=4), CCW winding matching pymunk.Poly
_SCALE = 30.0
_LENGTH = 4.0
TEE_VERTS_1 = [
    (-_LENGTH * _SCALE / 2.0, 0.0),
    (_LENGTH * _SCALE / 2.0, 0.0),
    (_LENGTH * _SCALE / 2.0, _SCALE),
    (-_LENGTH * _SCALE / 2.0, _SCALE),
]
TEE_VERTS_2 = [
    (-_SCALE / 2.0, _SCALE),
    (_SCALE / 2.0, _SCALE),
    (_SCALE / 2.0, _LENGTH * _SCALE),
    (-_SCALE / 2.0, _LENGTH * _SCALE),
]


class PushTChipmunkEnv:
    """Bit-faithful Chipmunk2D 7.0.3 implementation of huggingface/gym-pusht (PushT-v0)."""

    ARENA_SIZE = 512.0
    PUSHER_RADIUS = 15.0
    GOAL_POSE = np.array([256.0, 256.0, math.pi / 4.0], dtype=np.float64)
    SUCCESS_THRESHOLD = 0.95
    MAX_EPISODE_STEPS = 300

    def __init__(self, damping=0.0, block_cog=None, friction=1.0, k_p=100.0, k_v=20.0, control_hz=10.0, dt=0.01):
        self.damping = float(damping)
        self.block_cog_override = block_cog
        self.friction = float(friction)
        self.k_p = float(k_p)
        self.k_v = float(k_v)
        self.control_hz = float(control_hz)
        self.dt = float(dt)
        self.n_substeps = int(round(1.0 / (self.dt * self.control_hz)))
        self.goal_pose = self.GOAL_POSE.copy()

        self._space = None
        self._bodies = []
        self._shapes = []
        self._agent = None
        self._block = None
        self._step_count = 0
        self._rng = np.random.default_rng(0)

        # Precompute goal Shapely geometry (strictly for evaluator coverage — NEVER exposed to agent!)
        self._goal_geom = self._pose_to_shapely(self.goal_pose[0], self.goal_pose[1], self.goal_pose[2])
        self._goal_area = self._goal_geom.area

    def _free_space(self):
        for sh in self._shapes:
            _LIB.cpShapeFree(sh)
        for bd in self._bodies:
            _LIB.cpBodyFree(bd)
        if self._space is not None:
            _LIB.cpSpaceFree(self._space)
        self._shapes = []
        self._bodies = []
        self._space = None
        self._agent = None
        self._block = None

    def __del__(self):
        self._free_space()

    def _pose_to_shapely(self, px, py, angle):
        """Transform T-block vertices from local coords using (px, py, angle) as in gym-pusht."""
        c, s = math.cos(angle), math.sin(angle)
        polys = []
        for verts in (TEE_VERTS_1, TEE_VERTS_2):
            wpts = [(px + c * vx - s * vy, py + s * vx + c * vy) for (vx, vy) in verts]
            polys.append(Polygon(wpts))
        with np.errstate(divide="ignore", invalid="ignore"):
            return unary_union(polys)

    def _block_to_shapely(self):
        """Use Chipmunk's exact cpBodyLocalToWorld on every T-block vertex."""
        polys = []
        for verts in (TEE_VERTS_1, TEE_VERTS_2):
            wpts = []
            for vx, vy in verts:
                wv = _LIB.cpBodyLocalToWorld(self._block, cpVect(vx, vy))
                wpts.append((wv.x, wv.y))
            polys.append(Polygon(wpts))
        with np.errstate(divide="ignore", invalid="ignore"):
            return unary_union(polys)

    def _setup(self):
        self._free_space()
        space = _LIB.cpSpaceNew()
        _LIB.cpSpaceSetGravity(space, cpVect(0.0, 0.0))
        _LIB.cpSpaceSetDamping(space, self.damping)
        self._space = space

        static_body = _LIB.cpSpaceGetStaticBody(space)
        wall_defs = [
            ((5.0, 506.0), (5.0, 5.0)),
            ((5.0, 5.0), (506.0, 5.0)),
            ((506.0, 5.0), (506.0, 506.0)),
            ((5.0, 506.0), (506.0, 506.0)),
        ]
        for (ax, ay), (bx, by) in wall_defs:
            seg = _LIB.cpSegmentShapeNew(static_body, cpVect(ax, ay), cpVect(bx, by), 2.0)
            _LIB.cpShapeSetFriction(seg, self.friction)
            _LIB.cpSpaceAddShape(space, seg)
            self._shapes.append(seg)

        # Kinematic circular pusher (radius 15)
        agent_body = _LIB.cpBodyNewKinematic()
        _LIB.cpBodySetPosition(agent_body, cpVect(256.0, 400.0))
        agent_shape = _LIB.cpCircleShapeNew(agent_body, self.PUSHER_RADIUS, cpVect(0.0, 0.0))
        _LIB.cpShapeSetFriction(agent_shape, self.friction)
        _LIB.cpSpaceAddBody(space, agent_body)
        _LIB.cpSpaceAddShape(space, agent_shape)
        self._bodies.append(agent_body)
        self._shapes.append(agent_shape)
        self._agent = agent_body

        # Dynamic T-block matching gym-pusht add_tee
        v1_arr = _make_cpv_array(TEE_VERTS_1)
        v2_arr = _make_cpv_array(TEE_VERTS_2)
        mass = 1.0
        inertia1 = _LIB.cpMomentForPoly(mass, 4, v1_arr, cpVect(0.0, 0.0), 0.0)
        inertia2 = _LIB.cpMomentForPoly(mass, 4, v1_arr, cpVect(0.0, 0.0), 0.0)  # exact gym-pusht formula
        block_body = _LIB.cpBodyNew(mass, inertia1 + inertia2)

        sh1 = _LIB.cpPolyShapeNew(block_body, 4, v1_arr, _CP_TRANSFORM_IDENTITY, 0.0)
        sh2 = _LIB.cpPolyShapeNew(block_body, 4, v2_arr, _CP_TRANSFORM_IDENTITY, 0.0)
        _LIB.cpShapeSetFriction(sh1, self.friction)
        _LIB.cpShapeSetFriction(sh2, self.friction)

        c1 = _LIB.cpCentroidForPoly(4, v1_arr)
        c2 = _LIB.cpCentroidForPoly(4, v2_arr)
        cog = (
            cpVect(float(self.block_cog_override[0]), float(self.block_cog_override[1]))
            if self.block_cog_override is not None
            else cpVect((c1.x + c2.x) * 0.5, (c1.y + c2.y) * 0.5)
        )
        _LIB.cpBodySetCenterOfGravity(block_body, cog)
        _LIB.cpBodySetAngle(block_body, 0.0)
        _LIB.cpBodySetPosition(block_body, cpVect(256.0, 300.0))

        _LIB.cpSpaceAddBody(space, block_body)
        _LIB.cpSpaceAddShape(space, sh1)
        _LIB.cpSpaceAddShape(space, sh2)
        self._bodies.append(block_body)
        self._shapes.extend([sh1, sh2])
        self._block = block_body

    def _get_block_origin_world(self):
        """Return world position of block local origin (0, 0), matching pymunk body.position."""
        wv = _LIB.cpBodyLocalToWorld(self._block, cpVect(0.0, 0.0))
        return wv.x, wv.y

    def _set_block_origin_and_angle(self, px, py, angle):
        """Place block so its local origin (0,0) is at (px, py) with orientation `angle`."""
        # Note: cpBodySetPosition sets the CoG world pos in Chipmunk7? Let's match exact pymunk!
        # In Chipmunk 7, cpBodySetPosition sets body->p = pos + cpvrotate(cog, rot) (local origin -> pos)!
        _LIB.cpBodySetAngle(self._block, float(angle))
        _LIB.cpBodySetPosition(self._block, cpVect(float(px), float(py)))

    def get_obs(self):
        """Return strictly standard 5D PushT-v0 state: [agent_x, agent_y, block_x, block_y, block_angle]."""
        ap = _LIB.cpBodyGetPosition(self._agent)
        bp = _LIB.cpBodyGetPosition(self._block)
        ba = _LIB.cpBodyGetAngle(self._block) % (2.0 * math.pi)
        return np.array([ap.x, ap.y, bp.x, bp.y, ba], dtype=np.float64)

    def get_coverage(self):
        """Evaluator-only exact Shapely area coverage (NEVER passed to agent!)."""
        block_geom = self._block_to_shapely()
        return float(self._goal_geom.intersection(block_geom).area / self._goal_area)

    def reset(self, seed=None, reset_to_state=None):
        if seed is not None:
            self._rng = np.random.default_rng(int(seed))
        self._setup()
        self._step_count = 0

        if reset_to_state is not None:
            state = np.asarray(reset_to_state, dtype=np.float64)
        else:
            state = np.array([
                float(self._rng.integers(50, 450)),
                float(self._rng.integers(50, 450)),
                float(self._rng.integers(100, 400)),
                float(self._rng.integers(100, 400)),
                float(self._rng.uniform(-math.pi, math.pi)),
            ], dtype=np.float64)

        _LIB.cpBodySetPosition(self._agent, cpVect(float(state[0]), float(state[1])))
        _LIB.cpBodySetVelocity(self._agent, cpVect(0.0, 0.0))
        self._set_block_origin_and_angle(state[2], state[3], state[4])
        _LIB.cpSpaceStep(self._space, self.dt)

        obs = self.get_obs()
        cov = self.get_coverage()
        return obs, {"coverage": cov, "is_success": cov > self.SUCCESS_THRESHOLD, "goal_pose": self.goal_pose.copy()}

    def step(self, action):
        ax = float(np.clip(action[0], 0.0, self.ARENA_SIZE))
        ay = float(np.clip(action[1], 0.0, self.ARENA_SIZE))

        for _ in range(self.n_substeps):
            ap = _LIB.cpBodyGetPosition(self._agent)
            av = _LIB.cpBodyGetVelocity(self._agent)
            acc_x = self.k_p * (ax - ap.x) + self.k_v * (0.0 - av.x)
            acc_y = self.k_p * (ay - ap.y) + self.k_v * (0.0 - av.y)
            _LIB.cpBodySetVelocity(self._agent, cpVect(av.x + acc_x * self.dt, av.y + acc_y * self.dt))
            _LIB.cpSpaceStep(self._space, self.dt)

        self._step_count += 1
        obs = self.get_obs()
        cov = self.get_coverage()
        reward = float(np.clip(cov / self.SUCCESS_THRESHOLD, 0.0, 1.0))
        is_success = bool(cov > self.SUCCESS_THRESHOLD)
        terminated = is_success
        truncated = bool(self._step_count >= self.MAX_EPISODE_STEPS and not terminated)
        return obs, reward, terminated, truncated, {
            "coverage": cov,
            "is_success": is_success,
            "goal_pose": self.goal_pose.copy(),
        }
