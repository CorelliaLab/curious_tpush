"""K2 Curious Manipulator Agent for standard Chipmunk2D / pymunk Push-T.

Zero demonstrations, zero neural networks, zero wrench sensor, zero shape oracle,
zero hardcoded PD gains (k_p, k_v learned online from free pusher motion!).
Observes ONLY standard 5D PushT-v0 state [agent_x, agent_y, block_x, block_y, block_angle]
and target pose [gx, gy, gth].

Core white-box factorization building directly on K1_leak_excision:
  1. Online effector PD dynamics identification (learns pusher step-response [c_pos, c_vel] online!)
  2. Pure kinematic contact detection (block motion delta -> tactile boundary paint + free-space carving)
  3. Object-local 31x31 occupancy grid (bump_grid) + wide-clearance inflated Dijkstra circling
  4. Diverse boundary contact affordance bank (up to 48 faces/directions, refined on contact onset)
  5. Vectorized online 12-feature polynomial limit-surface Huber-RLS + local Gaussian kernel residual
  6. Closed-loop Focus precision micro-nudging + Boredom/Frustration limit-cycle face switching
  7. Polar-log procedural skill memory arbitrated by live-model rollouts
"""

import heapq
import math
import numpy as np


def wrap_angle(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def wrap_angle_arr(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def world_to_local(wx, wy, bx, by, bth):
    dx = wx - bx
    dy = wy - by
    c, s = math.cos(bth), math.sin(bth)
    return c * dx + s * dy, -s * dx + c * dy


def local_to_world(lx, ly, bx, by, bth):
    c, s = math.cos(bth), math.sin(bth)
    return bx + c * lx - s * ly, by + s * lx + c * ly


def vec_world_to_local(vx, vy, bth):
    c, s = math.cos(bth), math.sin(bth)
    return c * vx + s * vy, -s * vx + c * vy


def limit_surface_features_batch(rx, ry, ux, uy, scale=100.0):
    """Vectorized 12-D white-box kinematic limit-surface polynomial basis (N, 12)."""
    rx_s = rx / scale
    ry_s = ry / scale
    ux_s = ux / scale
    uy_s = uy / scale
    m0 = rx_s * uy_s - ry_s * ux_s
    um = np.hypot(ux_s, uy_s)
    return np.stack([
        ux_s,
        uy_s,
        m0,
        ux_s * m0,
        uy_s * m0,
        rx_s * um,
        ry_s * um,
        m0 * np.abs(m0),
        ux_s * rx_s,
        uy_s * ry_s,
        ux_s * ry_s,
        uy_s * rx_s,
    ], axis=-1)


class OnlineEffectorLearner:
    """Learns pusher 1-step PD response: dp_a = c_pos * (action - p_a) + c_vel * prev_dp_a."""

    def __init__(self):
        self.theta = np.array([0.30, 0.25], dtype=np.float64)
        self.P = np.eye(2, dtype=np.float64) * 2.0
        self.n_updates = 0

    def update(self, err_x, err_y, prev_dx, prev_dy, obs_dx, obs_dy):
        for e, pd, od in ((err_x, prev_dx, obs_dx), (err_y, prev_dy, obs_dy)):
            if abs(e) < 0.5 and abs(pd) < 0.5:
                continue
            phi = np.array([e, pd], dtype=np.float64)
            pred = float(self.theta @ phi)
            innov = float(np.clip(od - pred, -15.0, 15.0))
            P_phi = self.P @ phi
            denom = 0.995 + float(phi @ P_phi)
            if denom <= 1e-8 or not math.isfinite(denom):
                self.P = np.eye(2, dtype=np.float64) * 1.0
                continue
            k = P_phi / denom
            self.theta += innov * k
            # Symmetrized bounded-trace covariance update (prevents windup on correlated inputs)
            P_new = (self.P - np.outer(k, P_phi)) / 0.995
            P_new = 0.5 * (P_new + P_new.T)
            tr = float(np.trace(P_new))
            if not np.all(np.isfinite(P_new)) or tr <= 0.0:
                P_new = np.eye(2, dtype=np.float64) * 1.0
            elif tr > 4.0:
                P_new *= (4.0 / tr)
            self.P = P_new
            self.theta[0] = float(np.clip(self.theta[0], 0.12, 0.85))
            self.theta[1] = float(np.clip(self.theta[1], 0.0, 0.70))
            self.n_updates += 1

    def invert_for_step(self, cur_x, cur_y, prev_dx, prev_dy, des_dx, des_dy, max_err=95.0):
        """Compute PD action target to achieve desired 1-step pusher displacement (des_dx, des_dy)."""
        c_pos, c_vel = self.theta[0], self.theta[1]
        ex = (des_dx - c_vel * prev_dx) / max(0.15, c_pos)
        ey = (des_dy - c_vel * prev_dy) / max(0.15, c_pos)
        em = math.hypot(ex, ey)
        if em > max_err:
            ex = ex * (max_err / em)
            ey = ey * (max_err / em)
        return cur_x + ex, cur_y + ey


class HuberRLSLimitSurface:
    """Fast vectorized online 12-feature Huber-clipped RLS + local kernel residual."""

    def __init__(self, n_feat=12, lam=0.9985, delta_lin=10.0, delta_rot=0.22, max_mem=500):
        self.n_feat = n_feat
        self.lam = lam
        self.delta_lin = delta_lin
        self.delta_rot = delta_rot
        self.max_mem = max_mem

        self.W = np.zeros((3, n_feat), dtype=np.float64)
        self.W[0, 0] = 55.0
        self.W[1, 1] = 55.0
        self.W[2, 2] = 0.75
        self.P = np.eye(n_feat, dtype=np.float64) * 25.0
        self.n_updates = 0

        self.mem_r = np.zeros((max_mem, 2), dtype=np.float64)
        self.mem_u = np.zeros((max_mem, 2), dtype=np.float64)
        self.mem_res = np.zeros((max_mem, 3), dtype=np.float64)
        self.mem_count = 0
        self.mem_ptr = 0
        self.ema_err = 1.0

    def predict_batch(self, rx, ry, ux, uy):
        """Vectorized prediction for M candidates: returns (M, 3) array [dx_loc, dy_loc, dth]."""
        phi = limit_surface_features_batch(rx, ry, ux, uy)
        base = phi @ self.W.T
        n = self.mem_count
        if n < 10:
            return base

        mr = self.mem_r[:n]
        mu = self.mem_u[:n]
        mres = self.mem_res[:n]

        dr2 = (rx[:, None] - mr[None, :, 0]) ** 2 + (ry[:, None] - mr[None, :, 1]) ** 2
        du2 = (ux[:, None] - mu[None, :, 0]) ** 2 + (uy[:, None] - mu[None, :, 1]) ** 2
        w = np.exp(-0.5 * (dr2 * (1.0 / (24.0 ** 2)) + du2 * (1.0 / (16.0 ** 2))))
        w_sum = np.sum(w, axis=1, keepdims=True)
        corr = (w @ mres) / (w_sum + 0.5)
        corr = np.where(w_sum >= 0.15, corr, 0.0)
        return base + corr

    def update(self, rx, ry, ux, uy, dx_loc, dy_loc, dth):
        phi = limit_surface_features_batch(
            np.array([rx]), np.array([ry]), np.array([ux]), np.array([uy])
        )[0]
        y = np.array([dx_loc, dy_loc, dth], dtype=np.float64)
        pred = self.W @ phi
        err = y - pred

        norm_err = math.hypot(err[0], err[1]) / 10.0 + abs(err[2]) / 0.12
        self.ema_err = 0.88 * self.ema_err + 0.12 * min(4.0, norm_err)

        err_c = np.array([
            np.clip(err[0], -self.delta_lin, self.delta_lin),
            np.clip(err[1], -self.delta_lin, self.delta_lin),
            np.clip(err[2], -self.delta_rot, self.delta_rot),
        ], dtype=np.float64)

        P_phi = self.P @ phi
        denom = self.lam + float(phi @ P_phi)
        if denom <= 1e-8 or not math.isfinite(denom):
            self.P = np.eye(self.n_feat, dtype=np.float64) * 18.0
            P_phi = self.P @ phi
            denom = self.lam + float(phi @ P_phi)
        k = P_phi / max(1e-8, denom)
        self.W += np.outer(err_c, k)
        P_new = (self.P - np.outer(k, P_phi)) / self.lam
        P_new = 0.5 * (P_new + P_new.T)
        tr = float(np.trace(P_new))
        if not np.all(np.isfinite(P_new)) or tr <= 0.0:
            P_new = np.eye(self.n_feat, dtype=np.float64) * 18.0
        elif tr > 400.0:
            P_new *= (400.0 / tr)
        self.P = P_new
        self.n_updates += 1

        post_res = y - (self.W @ phi)
        idx = self.mem_ptr
        self.mem_r[idx, 0] = rx
        self.mem_r[idx, 1] = ry
        self.mem_u[idx, 0] = ux
        self.mem_u[idx, 1] = uy
        self.mem_res[idx] = post_res
        self.mem_ptr = (idx + 1) % self.max_mem
        if self.mem_count < self.max_mem:
            self.mem_count += 1

    def thaw_for_shift(self):
        self.P = np.eye(self.n_feat, dtype=np.float64) * 18.0
        if self.mem_count > 24:
            idxs = [(self.mem_ptr - 24 + i) % self.max_mem for i in range(24)]
            self.mem_r[:24] = self.mem_r[idxs]
            self.mem_u[:24] = self.mem_u[idxs]
            self.mem_res[:24] = self.mem_res[idxs]
            self.mem_count = 24
            self.mem_ptr = 24 % self.max_mem


class CuriousPushTAgent:
    """Zero-demo, zero-wrench-oracle, zero-shape-oracle curious pushing agent for Chipmunk2D Push-T."""

    ARENA_SIZE = 512.0
    WALL_MIN = 22.0
    WALL_MAX = 490.0
    PUSHER_R = 15.0

    # Object-local occupancy grid: 39x39 covering [-195, 195] px (10 px/cell)
    # Large enough to leave a full unobstructed circling corridor around the entire object
    GRID_N = 39
    GRID_HALF = 195.0
    GRID_CELL = 10.0

    def __init__(self, seed=0, explore_steps=1500):
        self.rng = np.random.default_rng(int(seed))
        self.explore_steps = int(explore_steps)
        self.total_steps = 0

        self.bump_grid = np.zeros((self.GRID_N, self.GRID_N), dtype=np.float64)
        self.free_grid = np.zeros((self.GRID_N, self.GRID_N), dtype=np.float64)
        self._grid_dirty = True
        self._inf_cost = np.zeros((self.GRID_N, self.GRID_N), dtype=np.float64)
        self._cached_centroid = (0.0, 35.0)
        self._cached_rms = 58.0

        self.affordances = []
        self.max_affordances = 48
        self.effector = OnlineEffectorLearner()
        self.model = HuberRLSLimitSurface()
        self.last_thaw_update = -999
        self.skills = []
        self.max_skills = 40

        self.reset_episode()

    def reset_episode(self):
        self.prev_obs = None
        self.prev_action = None
        self.prev_dp = (0.0, 0.0)
        self.was_in_contact = False
        self.ep_steps = 0
        self.probe_angle = float(self.rng.uniform(0.0, 2.0 * math.pi))
        self.probe_phase = "outer"
        self.probe_timer = 0
        self.probe_offset = 0.0

        self.active_aff_idx = -1
        self.active_push_ang = 0.0
        self.active_push_mag = 16.0
        self.stage = "approach"  # 'approach' | 'engage' | 'push'
        self.stage_timer = 0
        self.push_steps_done = 0
        self.replan_counter = 0

        self.surprise = 0.0
        self.boredom = 0.0
        self.focus = 0.0
        self.frustration = 0.0
        self.ep_best_cost = float("inf")
        self.no_progress_steps = 0
        self.aff_cooldowns = {}

        # Read-only telemetry for interactive Mind HUD & replay overlays (zero effect on control/learning)
        self.last_stage_label = "explore"
        self.last_path_world = []
        self.last_pred_pose = None
        self.last_thawed = False

    def _loc_to_cell(self, lx, ly):
        gx = int(np.clip(math.floor((lx + self.GRID_HALF) / self.GRID_CELL), 0, self.GRID_N - 1))
        gy = int(np.clip(math.floor((ly + self.GRID_HALF) / self.GRID_CELL), 0, self.GRID_N - 1))
        return gx, gy

    def _cell_to_loc(self, gx, gy):
        return (
            -self.GRID_HALF + (gx + 0.5) * self.GRID_CELL,
            -self.GRID_HALF + (gy + 0.5) * self.GRID_CELL,
        )

    def _refresh_grid_cache(self):
        if not self._grid_dirty:
            return
        self._grid_dirty = False
        N = self.GRID_N
        inf = np.zeros((N, N), dtype=np.float64)
        ys, xs = np.where(self.bump_grid >= 0.28)
        if len(xs) >= 4:
            lxs = -self.GRID_HALF + (xs + 0.5) * self.GRID_CELL
            lys = -self.GRID_HALF + (ys + 0.5) * self.GRID_CELL
            cx = float(np.mean(lxs))
            cy = float(np.mean(lys))
            rms = math.sqrt(float(np.mean((lxs - cx) ** 2 + (lys - cy) ** 2)))
            self._cached_centroid = (cx, cy)
            self._cached_rms = float(np.clip(rms * 1.18, 42.0, 95.0))
        # Inflate by 3 cells (30 px > pusher radius 15 px + safety margin) so circling NEVER grazes the block!
        for sy, sx in zip(ys, xs):
            y0, y1 = max(0, sy - 3), min(N, sy + 4)
            x0, x1 = max(0, sx - 3), min(N, sx + 4)
            for yy in range(y0, y1):
                for xx in range(x0, x1):
                    d2 = (xx - sx) ** 2 + (yy - sy) ** 2
                    if d2 <= 9:
                        pen = 480.0 if d2 <= 4 else 160.0
                        if pen > inf[yy, xx]:
                            inf[yy, xx] = pen
        self._inf_cost = inf

    def pose_cost(self, bx, by, bth, goal_pose):
        self._refresh_grid_cache()
        gx, gy, gth = float(goal_pose[0]), float(goal_pose[1]), float(goal_pose[2])
        clx, cly = self._cached_centroid
        bcx, bcy = local_to_world(clx, cly, bx, by, bth)
        gcx, gcy = local_to_world(clx, cly, gx, gy, gth)
        dx = bcx - gcx
        dy = bcy - gcy
        dth = wrap_angle(bth - gth)
        r_ang = self._cached_rms
        return dx * dx + dy * dy + (r_ang * dth) ** 2

    def _carve_free_disk(self, lx, ly, radius=13.5):
        r_cells = int(math.ceil(radius / self.GRID_CELL))
        gx0, gy0 = self._loc_to_cell(lx, ly)
        changed = False
        for dy in range(-r_cells, r_cells + 1):
            ny = gy0 + dy
            if ny < 0 or ny >= self.GRID_N:
                continue
            for dx in range(-r_cells, r_cells + 1):
                nx = gx0 + dx
                if nx < 0 or nx >= self.GRID_N:
                    continue
                clx, cly = self._cell_to_loc(nx, ny)
                if math.hypot(clx - lx, cly - ly) <= radius:
                    prev = self.bump_grid[ny, nx]
                    if prev > 0.0:
                        self.bump_grid[ny, nx] = max(0.0, prev - 0.18)
                        if prev >= 0.28 and self.bump_grid[ny, nx] < 0.28:
                            changed = True
                    self.free_grid[ny, nx] = min(1.0, self.free_grid[ny, nx] + 0.15)
        if changed:
            self._grid_dirty = True

    def _paint_contact(self, plx, ply, dir_lx, dir_ly, strength=0.45):
        """Paint only the crisp boundary cell at contact point (no deep smearing)."""
        px = plx + dir_lx * (self.PUSHER_R + 1.5)
        py = ply + dir_ly * (self.PUSHER_R + 1.5)
        if abs(px) < self.GRID_HALF and abs(py) < self.GRID_HALF:
            gx, gy = self._loc_to_cell(px, py)
            prev = self.bump_grid[gy, gx]
            self.bump_grid[gy, gx] = min(1.0, prev + strength)
            if prev < 0.28 and self.bump_grid[gy, gx] >= 0.28:
                self._grid_dirty = True

    def _record_affordance(self, plx, ply, dir_lx, dir_ly):
        """Record boundary push site with safe standoff strictly outside the 30 px inflated halo."""
        rx = plx + dir_lx * self.PUSHER_R
        ry = ply + dir_ly * self.PUSHER_R

        best_i = -1
        best_d = 17.0
        for i, aff in enumerate(self.affordances):
            d = math.hypot(aff["rx"] - rx, aff["ry"] - ry)
            dot = aff["nx"] * dir_lx + aff["ny"] * dir_ly
            if d < best_d and dot > 0.78:
                best_d = d
                best_i = i

        if best_i >= 0:
            aff = self.affordances[best_i]
            eta = 1.0 / min(18.0, aff["hits"] + 2.0)
            aff["rx"] = (1.0 - eta) * aff["rx"] + eta * rx
            aff["ry"] = (1.0 - eta) * aff["ry"] + eta * ry
            nx = (1.0 - eta) * aff["nx"] + eta * dir_lx
            ny = (1.0 - eta) * aff["ny"] + eta * dir_ly
            nm = math.hypot(nx, ny) + 1e-8
            aff["nx"], aff["ny"] = nx / nm, ny / nm
            # Standoff 34 px outside surface (strictly outside 30 px inflated halo!), engage at 16.5 px
            aff["sx"] = aff["rx"] - aff["nx"] * (self.PUSHER_R + 19.0)
            aff["sy"] = aff["ry"] - aff["ny"] * (self.PUSHER_R + 19.0)
            aff["ex"] = aff["rx"] - aff["nx"] * (self.PUSHER_R + 1.5)
            aff["ey"] = aff["ry"] - aff["ny"] * (self.PUSHER_R + 1.5)
            aff["hits"] += 1
            aff["last_used"] = self.total_steps
        else:
            aff = {
                "rx": rx, "ry": ry,
                "nx": dir_lx, "ny": dir_ly,
                "sx": rx - dir_lx * (self.PUSHER_R + 19.0),
                "sy": ry - dir_ly * (self.PUSHER_R + 19.0),
                "ex": rx - dir_lx * (self.PUSHER_R + 1.5),
                "ey": ry - dir_ly * (self.PUSHER_R + 1.5),
                "hits": 1,
                "last_used": self.total_steps,
            }
            if len(self.affordances) < self.max_affordances:
                self.affordances.append(aff)
            else:
                worst_i = min(range(len(self.affordances)), key=lambda k: (self.affordances[k]["hits"], self.affordances[k]["last_used"]))
                if self.affordances[worst_i]["hits"] <= 2:
                    self.affordances[worst_i] = aff

    def _plan_path_local(self, start_lx, start_ly, goal_lx, goal_ly, bx, by, bth):
        """8-connected Dijkstra on wide-clearance inflated bump_grid."""
        self._refresh_grid_cache()
        N = self.GRID_N
        sgx, sgy = self._loc_to_cell(start_lx, start_ly)
        ggx, ggy = self._loc_to_cell(goal_lx, goal_ly)
        if (sgx, sgy) == (ggx, ggy):
            return (goal_lx, goal_ly)

        # Fast straight-line clearance check
        steps = max(2, int(math.hypot(goal_lx - start_lx, goal_ly - start_ly) / 7.0))
        clear = True
        for k in range(1, steps):
            t = k / steps
            lx = start_lx + t * (goal_lx - start_lx)
            ly = start_ly + t * (goal_ly - start_ly)
            cx, cy = self._loc_to_cell(lx, ly)
            if self._inf_cost[cy, cx] > 10.0:
                clear = False
                break
        if clear:
            wx0, wy0 = local_to_world(start_lx, start_ly, bx, by, bth)
            wx1, wy1 = local_to_world(goal_lx, goal_ly, bx, by, bth)
            self.last_path_world = [[round(wx0, 1), round(wy0, 1)], [round(wx1, 1), round(wy1, 1)]]
            return (goal_lx, goal_ly)

        inf = self._inf_cost
        c_th, s_th = math.cos(bth), math.sin(bth)
        dist = [float("inf")] * (N * N)
        prev = [-1] * (N * N)
        s_idx = sgy * N + sgx
        g_idx = ggy * N + ggx
        dist[s_idx] = 0.0
        pq = [(0.0, sgx, sgy)]
        dirs = ((-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
                (-1, -1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (1, 1, 1.414))

        while pq:
            d, cx, cy = heapq.heappop(pq)
            c_idx = cy * N + cx
            if d > dist[c_idx]:
                continue
            if c_idx == g_idx:
                break
            for dx, dy, step_c in dirs:
                nx, ny = cx + dx, cy + dy
                if nx < 0 or nx >= N or ny < 0 or ny >= N:
                    continue
                n_idx = ny * N + nx
                pen = inf[ny, nx]
                if n_idx == g_idx or n_idx == s_idx:
                    pen *= 0.05
                clx = -self.GRID_HALF + (nx + 0.5) * self.GRID_CELL
                cly = -self.GRID_HALF + (ny + 0.5) * self.GRID_CELL
                wx = bx + c_th * clx - s_th * cly
                wy = by + s_th * clx + c_th * cly
                wpen = 400.0 if (wx < 18.0 or wx > 494.0 or wy < 18.0 or wy > 494.0) else 0.0
                nd = d + step_c + pen + wpen
                if nd < dist[n_idx]:
                    dist[n_idx] = nd
                    prev[n_idx] = c_idx
                    heapq.heappush(pq, (nd, nx, ny))

        if prev[g_idx] < 0:
            self.last_path_world = []
            return (goal_lx, goal_ly)

        path = [g_idx]
        cur = g_idx
        while prev[cur] >= 0 and cur != s_idx:
            cur = prev[cur]
            path.append(cur)
        path.reverse()

        # Store compact world-space polyline for live overlay visualization
        stride = max(1, len(path) // 8)
        pts = []
        for k in range(0, len(path), stride):
            plx_p, ply_p = self._cell_to_loc(path[k] % N, path[k] // N)
            wpx, wpy = local_to_world(plx_p, ply_p, bx, by, bth)
            pts.append([round(wpx, 1), round(wpy, 1)])
        wgx, wgy = local_to_world(goal_lx, goal_ly, bx, by, bth)
        pts.append([round(wgx, 1), round(wgy, 1)])
        self.last_path_world = pts

        look = 2 if self.focus > 0.35 else 3
        idx = min(len(path) - 1, look)
        if idx == len(path) - 1:
            return (goal_lx, goal_ly)
        p_idx = path[idx]
        return self._cell_to_loc(p_idx % N, p_idx // N)

    def observe_transition(self, prev_obs, action, obs, goal_pose):
        self.total_steps += 1
        self.ep_steps += 1
        self.last_thawed = False

        pax, pay, pbx, pby, pbth = prev_obs
        ax, ay, bx, by, bth = obs

        obs_dp_x, obs_dp_y = ax - pax, ay - pay
        dbx_w, dby_w = bx - pbx, by - pby
        dx_loc, dy_loc = vec_world_to_local(dbx_w, dby_w, pbth)
        dth = wrap_angle(bth - pbth)

        plx0, ply0 = world_to_local(pax, pay, pbx, pby, pbth)
        plx1, ply1 = world_to_local(ax, ay, pbx, pby, pbth)
        ux_loc, uy_loc = plx1 - plx0, ply1 - ply0
        u_mag = math.hypot(ux_loc, uy_loc)

        # Pure kinematic contact detection
        block_moved = math.hypot(dx_loc, dy_loc) > 0.25 or abs(dth) > 0.0025

        if not block_moved:
            # Learn own pusher PD response online from free motion!
            if action is not None:
                self.effector.update(action[0] - pax, action[1] - pay, self.prev_dp[0], self.prev_dp[1], obs_dp_x, obs_dp_y)
            cur_plx, cur_ply = world_to_local(ax, ay, bx, by, bth)
            self._carve_free_disk(cur_plx, cur_ply, radius=13.5)
            self._carve_free_disk(0.5 * (plx0 + cur_plx), 0.5 * (ply0 + cur_ply), radius=12.0)
        elif u_mag > 0.8:
            dir_lx, dir_ly = ux_loc / u_mag, uy_loc / u_mag
            is_clean_push = (self.stage in ("push", "engage")) or (self.total_steps < self.explore_steps)
            away_from_wall = (62.0 < pbx < 450.0) and (62.0 < pby < 450.0)

            alpha_mid = 0.55 if not self.was_in_contact else 0.70
            mid_plx = alpha_mid * plx0 + (1.0 - alpha_mid) * plx1
            mid_ply = alpha_mid * ply0 + (1.0 - alpha_mid) * ply1

            if is_clean_push:
                self._paint_contact(mid_plx, mid_ply, dir_lx, dir_ly, strength=0.45)
                self._record_affordance(mid_plx, mid_ply, dir_lx, dir_ly)
                if away_from_wall:
                    rx = mid_plx + dir_lx * self.PUSHER_R
                    ry = mid_ply + dir_ly * self.PUSHER_R
                    self.model.update(rx, ry, ux_loc, uy_loc, dx_loc, dy_loc, dth)

                    self.surprise = float(np.clip(self.model.ema_err / 1.5, 0.0, 1.0))
                    if (
                        self.model.n_updates > 60
                        and self.model.ema_err > 1.15
                        and (self.model.n_updates - self.last_thaw_update) > 28
                    ):
                        self.model.thaw_for_shift()
                        self.last_thaw_update = self.model.n_updates
                        self.skills.clear()
                        self.last_thawed = True
            else:
                # Accidental graze during approach: gently mark obstacle cell so Dijkstra routes wider next time,
                # but NEVER poison the limit-surface RLS model or affordance bank with tangential grazes!
                self._paint_contact(mid_plx, mid_ply, dir_lx, dir_ly, strength=0.22)

            prev_cost = self.pose_cost(pbx, pby, pbth, goal_pose)
            cur_cost = self.pose_cost(bx, by, bth, goal_pose)
            if is_clean_push and prev_cost - cur_cost > 150.0 and self.active_aff_idx >= 0:
                self._record_skill(pbx, pby, pbth, goal_pose, self.active_aff_idx, self.active_push_ang, self.active_push_mag, prev_cost - cur_cost)

        self.prev_dp = (obs_dp_x, obs_dp_y)
        self.was_in_contact = block_moved

        cur_cost = self.pose_cost(bx, by, bth, goal_pose)
        clx, cly = self._cached_centroid
        bcx, bcy = local_to_world(clx, cly, bx, by, bth)
        gcx, gcy = local_to_world(clx, cly, goal_pose[0], goal_pose[1], goal_pose[2])
        dist = math.hypot(bcx - gcx, bcy - gcy)
        ang_err = abs(wrap_angle(bth - goal_pose[2]))

        if dist < 32.0 and ang_err < 0.35:
            target_focus = float(np.clip(1.0 - max(dist / 32.0, ang_err / 0.35) * 0.7, 0.25, 1.0))
            self.focus = 0.65 * self.focus + 0.35 * target_focus
        else:
            self.focus *= 0.85

        if cur_cost < self.ep_best_cost - max(4.0, 0.025 * self.ep_best_cost):
            self.ep_best_cost = cur_cost
            self.no_progress_steps = 0
            self.boredom = max(0.0, self.boredom - 0.30)
            self.frustration = max(0.0, self.frustration - 0.25)
        else:
            self.no_progress_steps += 1
            if self.no_progress_steps > 7:
                self.boredom = min(1.0, self.boredom + 0.14)
            if self.no_progress_steps > 18:
                self.frustration = min(1.0, self.frustration + 0.10)

    def _rel_goal_key(self, bx, by, bth, goal_pose):
        rx, ry = world_to_local(goal_pose[0], goal_pose[1], bx, by, bth)
        dth = wrap_angle(goal_pose[2] - bth)
        return rx, ry, dth

    @staticmethod
    def _rel_dist(a, b):
        da = math.hypot(a[0], a[1])
        db = math.hypot(b[0], b[1])
        if da < 40.0 and db < 40.0:
            return math.hypot(a[0] - b[0], a[1] - b[1]) / 30.0 + abs(wrap_angle(a[2] - b[2])) * 1.4
        la = math.log1p(da / 40.0)
        lb = math.log1p(db / 40.0)
        pa = math.atan2(a[1], a[0])
        pb = math.atan2(b[1], b[0])
        return abs(la - lb) * 1.1 + abs(wrap_angle(pa - pb)) * 0.9 + abs(wrap_angle(a[2] - b[2])) * 1.0

    def _record_skill(self, bx, by, bth, goal_pose, aff_idx, push_ang, push_mag, gain):
        key = self._rel_goal_key(bx, by, bth, goal_pose)
        for sk in self.skills:
            if self._rel_dist(sk["key"], key) < 0.35:
                if gain > sk["gain"]:
                    sk["aff_idx"] = aff_idx
                    sk["push_ang"] = push_ang
                    sk["push_mag"] = push_mag
                    sk["gain"] = 0.7 * sk["gain"] + 0.3 * gain
                sk["uses"] += 1
                return
        if len(self.skills) < self.max_skills:
            self.skills.append({
                "key": key, "aff_idx": aff_idx, "push_ang": push_ang,
                "push_mag": push_mag, "gain": gain, "uses": 1,
            })

    def _step_toward_world(self, ax, ay, tx, ty, max_step=24.0):
        """Rate-limited, learned-PD-inverted smooth pusher motion (prevents ballistic ramming!)."""
        dx, dy = tx - ax, ty - ay
        d = math.hypot(dx, dy)
        if d > max_step:
            dx = dx * (max_step / d)
            dy = dy * (max_step / d)
        cmd_x, cmd_y = self.effector.invert_for_step(ax, ay, self.prev_dp[0], self.prev_dp[1], dx, dy, max_err=90.0)
        return np.array([np.clip(cmd_x, self.WALL_MIN, self.WALL_MAX), np.clip(cmd_y, self.WALL_MIN, self.WALL_MAX)])

    def _curious_probe_action(self, obs):
        """Gentle, rate-limited radial poking to map all sides of unknown block without wall-slamming."""
        ax, ay, bx, by, bth = obs
        self._refresh_grid_cache()
        self.probe_timer += 1
        clx, cly = self._cached_centroid
        plx, ply = world_to_local(ax, ay, bx, by, bth)

        if self.probe_phase == "outer":
            tx_l = clx + math.cos(self.probe_angle) * 112.0 + (-math.sin(self.probe_angle)) * self.probe_offset
            ty_l = cly + math.sin(self.probe_angle) * 112.0 + math.cos(self.probe_angle) * self.probe_offset
            wp_lx, wp_ly = self._plan_path_local(plx, ply, tx_l, ty_l, bx, by, bth)
            wx, wy = local_to_world(wp_lx, wp_ly, bx, by, bth)
            if math.hypot(plx - tx_l, ply - ty_l) < 18.0 or self.probe_timer > 16:
                self.probe_phase = "inward"
                self.probe_timer = 0
            return self._step_toward_world(ax, ay, wx, wy, max_step=24.0)

        # Gentle inward poke (max 14 px/step so we map boundaries crisply without punting block into wall!)
        tx_l = clx + (-math.sin(self.probe_angle)) * self.probe_offset
        ty_l = cly + math.cos(self.probe_angle) * self.probe_offset
        wx, wy = local_to_world(tx_l, ty_l, bx, by, bth)
        if self.probe_timer > 12 or (self.was_in_contact and self.probe_timer > 3) or math.hypot(plx - tx_l, ply - ty_l) < 10.0:
            self.probe_angle = (self.probe_angle + 0.68 + float(self.rng.uniform(-0.15, 0.15))) % (2.0 * math.pi)
            self.probe_offset = float(self.rng.uniform(-46.0, 46.0))
            self.probe_phase = "outer"
            self.probe_timer = 0
        return self._step_toward_world(ax, ay, wx, wy, max_step=14.0)

    def _choose_best_push(self, obs, goal_pose):
        ax, ay, bx, by, bth = obs
        self._refresh_grid_cache()
        plx, ply = world_to_local(ax, ay, bx, by, bth)
        cur_cost = self.pose_cost(bx, by, bth, goal_pose)

        clx, cly = self._cached_centroid
        r_ang = self._cached_rms
        gx, gy, gth = float(goal_pose[0]), float(goal_pose[1]), float(goal_pose[2])
        bcx, bcy = local_to_world(clx, cly, bx, by, bth)
        gcx, gcy = local_to_world(clx, cly, gx, gy, gth)
        dist = math.hypot(bcx - gcx, bcy - gcy)
        ang_err = abs(wrap_angle(bth - gth))

        # Focus precision step ladder: 0.7 px micro-nudges right near 95% overlap!
        if dist < 5.0 and ang_err < 0.08:
            mags = (0.7, 1.5, 3.0, 6.0)
            n_hor = 1
        elif dist < 12.0 and ang_err < 0.16:
            mags = (1.4, 3.0, 6.0, 10.0)
            n_hor = 1
        elif dist < 26.0 and ang_err < 0.38:
            mags = (3.0, 6.5, 12.0, 18.0)
            n_hor = 1
        else:
            mags = (10.0, 18.0, 26.0)
            n_hor = 2

        ang_offs = (-0.42, -0.20, 0.0, 0.20, 0.42)
        travel_w = 0.025 if (dist < 22.0 or self.frustration > 0.30) else 0.40

        cand_aff, cand_ang, cand_mag = [], [], []
        cand_rx, cand_ry, cand_ux, cand_uy = [], [], [], []
        cand_extra = []

        for i, aff in enumerate(self.affordances):
            if aff["hits"] < 1:
                continue
            swx, swy = local_to_world(aff["sx"], aff["sy"], bx, by, bth)
            if swx < 20.0 or swx > 492.0 or swy < 20.0 or swy > 492.0:
                continue
            cd_pen = 500.0 if self.aff_cooldowns.get(i, 0) > self.ep_steps else 0.0
            travel = math.hypot(plx - aff["ex"], ply - aff["ey"])
            conf_pen = 18.0 / (aff["hits"] + 1.0)
            sticky_bonus = -min(10.0, 0.10 * cur_cost) if (i == self.active_aff_idx and self.stage == "push" and travel < 16.0) else 0.0
            base_pen = travel_w * travel + conf_pen + cd_pen + sticky_bonus
            base_dir = math.atan2(aff["ny"], aff["nx"])

            for ang_off in ang_offs:
                ca, sa = math.cos(base_dir + ang_off), math.sin(base_dir + ang_off)
                for mag in mags:
                    cand_aff.append(i)
                    cand_ang.append(ang_off)
                    cand_mag.append(mag)
                    cand_rx.append(aff["rx"])
                    cand_ry.append(aff["ry"])
                    cand_ux.append(ca * mag)
                    cand_uy.append(sa * mag)
                    cand_extra.append(base_pen)

        if not cand_aff:
            return None, cur_cost

        rx_a = np.asarray(cand_rx, dtype=np.float64)
        ry_a = np.asarray(cand_ry, dtype=np.float64)
        ux_a = np.asarray(cand_ux, dtype=np.float64)
        uy_a = np.asarray(cand_uy, dtype=np.float64)
        extra_a = np.asarray(cand_extra, dtype=np.float64)

        pred1 = self.model.predict_batch(rx_a, ry_a, ux_a, uy_a)
        c0, s0 = math.cos(bth), math.sin(bth)
        px = bx + c0 * pred1[:, 0] - s0 * pred1[:, 1]
        py = by + s0 * pred1[:, 0] + c0 * pred1[:, 1]
        pth = wrap_angle_arr(bth + pred1[:, 2])
        if n_hor == 2:
            c1, s1 = np.cos(pth), np.sin(pth)
            px = px + c1 * pred1[:, 0] - s1 * pred1[:, 1]
            py = py + s1 * pred1[:, 0] + c1 * pred1[:, 1]
            pth = wrap_angle_arr(pth + pred1[:, 2])

        cp, sp = np.cos(pth), np.sin(pth)
        pcx = px + cp * clx - sp * cly
        pcy = py + sp * clx + cp * cly
        dth_p = wrap_angle_arr(pth - gth)
        pc = (pcx - gcx) ** 2 + (pcy - gcy) ** 2 + (r_ang * dth_p) ** 2

        wall_pen = (
            np.minimum(0.0, pcx - 58.0) ** 2
            + np.minimum(0.0, 454.0 - pcx) ** 2
            + np.minimum(0.0, pcy - 58.0) ** 2
            + np.minimum(0.0, 454.0 - pcy) ** 2
        ) * 3.0

        scores = pc + wall_pen + extra_a
        best_k = int(np.argmin(scores))
        best_score = float(scores[best_k])
        best_choice = (cand_aff[best_k], cand_ang[best_k], cand_mag[best_k], float(pc[best_k]))

        if self.skills:
            rel_key = self._rel_goal_key(bx, by, bth, goal_pose)
            sk_match = [sk for sk in self.skills if sk["aff_idx"] < len(self.affordances) and self._rel_dist(sk["key"], rel_key) <= 0.45]
            if sk_match:
                srx = np.array([self.affordances[sk["aff_idx"]]["rx"] for sk in sk_match])
                sry = np.array([self.affordances[sk["aff_idx"]]["ry"] for sk in sk_match])
                sdir = np.array([math.atan2(self.affordances[sk["aff_idx"]]["ny"], self.affordances[sk["aff_idx"]]["nx"]) + sk["push_ang"] for sk in sk_match])
                smag = np.array([sk["push_mag"] for sk in sk_match])
                sp1 = self.model.predict_batch(srx, sry, np.cos(sdir) * smag, np.sin(sdir) * smag)
                spx = bx + c0 * sp1[:, 0] - s0 * sp1[:, 1]
                spy = by + s0 * sp1[:, 0] + c0 * sp1[:, 1]
                spth = wrap_angle_arr(bth + sp1[:, 2])
                c1, s1 = np.cos(spth), np.sin(spth)
                spx = spx + c1 * sp1[:, 0] - s1 * sp1[:, 1]
                spy = spy + s1 * sp1[:, 0] + c1 * sp1[:, 1]
                spth = wrap_angle_arr(spth + sp1[:, 2])
                cp, sp = np.cos(spth), np.sin(spth)
                spcx = spx + cp * clx - sp * cly
                spcy = spy + sp * clx + cp * cly
                spc = (spcx - gcx) ** 2 + (spcy - gcy) ** 2 + (r_ang * wrap_angle_arr(spth - gth)) ** 2
                bk = int(np.argmin(spc))
                if float(spc[bk]) < best_score * 0.96:
                    sk = sk_match[bk]
                    best_choice = (sk["aff_idx"], sk["push_ang"], sk["push_mag"], float(spc[bk]))

        return best_choice, cur_cost

    def act(self, obs, goal_pose, eval_mode=False):
        ax, ay, bx, by, bth = obs
        self.last_pred_pose = None

        need_explore = (
            (not eval_mode and self.total_steps < self.explore_steps)
            or len(self.affordances) < 10
            or self.model.n_updates < 50
        )
        if need_explore:
            self.last_stage_label = "explore"
            action = self._curious_probe_action(obs)
            self.prev_obs = obs.copy()
            self.prev_action = action.copy()
            return action

        if self.frustration >= 0.45 and self.active_aff_idx >= 0:
            self.aff_cooldowns[self.active_aff_idx] = self.ep_steps + 22
            self.active_aff_idx = -1
            self.stage = "approach"
            self.stage_timer = 0
            self.frustration *= 0.35
            self.no_progress_steps = 6

        # Replan when idle or every step during closed-loop push; COMMIT during approach to stop flip-flopping!
        self.replan_counter += 1
        do_replan = (
            self.active_aff_idx < 0
            or self.active_aff_idx >= len(self.affordances)
            or self.stage == "push"
        )
        if do_replan:
            choice, cur_cost = self._choose_best_push(obs, goal_pose)
            self.replan_counter = 0
            if choice is None:
                self.last_stage_label = "explore"
                action = self._curious_probe_action(obs)
                self.prev_obs = obs.copy()
                self.prev_action = action.copy()
                return action
            new_idx, new_ang, new_mag, _ = choice
            plx_c, ply_c = world_to_local(ax, ay, bx, by, bth)
            aff_new = self.affordances[new_idx]
            d_eng_new = math.hypot(plx_c - aff_new["ex"], ply_c - aff_new["ey"])
            if new_idx != self.active_aff_idx:
                self.active_aff_idx = new_idx
                if d_eng_new < 12.0:
                    self.stage = "push"
                elif d_eng_new < 20.0:
                    self.stage = "engage"
                else:
                    self.stage = "approach"
                self.stage_timer = 0
                self.push_steps_done = 0
            elif self.stage == "push" and d_eng_new > 18.0:
                self.stage = "approach"
                self.stage_timer = 0
                self.push_steps_done = 0
            self.active_push_ang = new_ang
            self.active_push_mag = new_mag

        aff = self.affordances[self.active_aff_idx]
        plx, ply = world_to_local(ax, ay, bx, by, bth)
        self.stage_timer += 1

        # Stage 1: Wide-clearance approach around bump_grid to safe standoff (NEVER timeout into blind ram!)
        if self.stage == "approach":
            d_stand = math.hypot(plx - aff["sx"], ply - aff["sy"])
            d_eng = math.hypot(plx - aff["ex"], ply - aff["ey"])
            if d_eng < 10.0:
                self.stage = "push"
                self.stage_timer = 0
            elif d_stand < 10.5:
                self.stage = "engage"
                self.stage_timer = 0
            elif self.stage_timer > 22:
                # Could not reach standoff cleanly -> cooldown this face & pick another (NEVER ram through block!)
                self.aff_cooldowns[self.active_aff_idx] = self.ep_steps + 20
                self.active_aff_idx = -1
                self.stage_timer = 0
                self.last_stage_label = "approach"
                self.last_path_world = []
                action = np.array([ax, ay], dtype=np.float64)
                self.prev_obs = obs.copy()
                self.prev_action = action.copy()
                return action
            else:
                self.last_stage_label = "approach"
                wp_lx, wp_ly = self._plan_path_local(plx, ply, aff["sx"], aff["sy"], bx, by, bth)
                wx, wy = local_to_world(wp_lx, wp_ly, bx, by, bth)
                step_cap = 24.0 if self.focus > 0.35 else 32.0
                action = self._step_toward_world(ax, ay, wx, wy, max_step=step_cap)
                self.prev_obs = obs.copy()
                self.prev_action = action.copy()
                return action

        # Stage 2: Soft-Touch Engage — glide gently from standoff straight to contact surface
        if self.stage == "engage":
            d_eng = math.hypot(plx - aff["ex"], ply - aff["ey"])
            if d_eng < 5.5 or self.was_in_contact or self.stage_timer > 6:
                self.stage = "push"
                self.stage_timer = 0
                self.push_steps_done = 0
            else:
                self.last_stage_label = "engage"
                wx, wy = local_to_world(aff["ex"], aff["ey"], bx, by, bth)
                self.last_path_world = [[round(float(ax), 1), round(float(ay), 1)], [round(wx, 1), round(wy, 1)]]
                action = self._step_toward_world(ax, ay, wx, wy, max_step=12.0)
                self.prev_obs = obs.copy()
                self.prev_action = action.copy()
                return action

        # Stage 3: Calibrated Closed-Loop Push using Learned Effector PD Inversion!
        self.last_stage_label = "push"
        self.last_path_world = []
        push_dir_ang = math.atan2(aff["ny"], aff["nx"]) + self.active_push_ang
        ux_cmd = math.cos(push_dir_ang) * self.active_push_mag
        uy_cmd = math.sin(push_dir_ang) * self.active_push_mag
        # Read-only ghost pose prediction from learned limit-surface model for HUD visualization
        p_out = self.model.predict_batch(
            np.array([aff["rx"]], dtype=np.float64),
            np.array([aff["ry"]], dtype=np.float64),
            np.array([ux_cmd], dtype=np.float64),
            np.array([uy_cmd], dtype=np.float64),
        )[0]
        c0, s0 = math.cos(bth), math.sin(bth)
        self.last_pred_pose = [
            round(float(bx + c0 * p_out[0] - s0 * p_out[1]), 2),
            round(float(by + s0 * p_out[0] + c0 * p_out[1]), 2),
            round(float(wrap_angle(bth + p_out[2])), 4),
        ]

        des_lx = plx + ux_cmd
        des_ly = ply + uy_cmd
        wx, wy = local_to_world(des_lx, des_ly, bx, by, bth)
        action = self._step_toward_world(ax, ay, wx, wy, max_step=max(1.0, self.active_push_mag * 1.15))

        self.push_steps_done += 1
        if self.push_steps_done > 6 and not self.was_in_contact:
            self.active_aff_idx = -1
            self.stage = "approach"
            self.stage_timer = 0
            self.push_steps_done = 0

        self.prev_obs = obs.copy()
        self.prev_action = action.copy()
        return action
