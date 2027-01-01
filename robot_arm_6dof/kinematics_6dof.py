#!/usr/bin/env python3
"""Forward & Inverse Kinematics (FK/IK) + Repeatability Resolution Check for 6-DOF Robot Arm.

Matches robot_arm_6dof.urdf exactly:
  A1: Z rotation at z = 0.090 m   (±160°)
  A2: Y rotation at z = +0.075 m  (-45° / +120°)   -> total A2 height = 0.165 m
  A3: Y rotation at z = +0.280 m  (-120° / +120°)  -> A2-A3 = 280 mm
  A4: Z rotation at z = +0.090 m  (±170°)
  A5: Y rotation at z = +0.160 m  (±100°)          -> A3-A5 = 250 mm (0.090 + 0.160)
  A6: Z rotation at z = +0.070 m  (±180°)
  TCP fixed offset: z = +0.030 m                   -> A5-TCP = 100 mm (0.070 + 0.030)
"""
import math
import random
import numpy as np

LIMITS_DEG = [
    (-160.0, 160.0),
    (-45.0,  120.0),
    (-120.0, 120.0),
    (-170.0, 170.0),
    (-100.0, 100.0),
    (-180.0, 180.0),
]
LIMITS_RAD = [(math.radians(a), math.radians(b)) for a, b in LIMITS_DEG]

# (axis, tz_m)
CHAIN = [
    ("z", 0.090),
    ("y", 0.075),
    ("y", 0.280),
    ("z", 0.090),
    ("y", 0.160),
    ("z", 0.070),
]
TCP_TZ = 0.030


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float)


def _rot_y(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], dtype=float)


def _trans_z(dz: float) -> np.ndarray:
    T = np.eye(4, dtype=float)
    T[2, 3] = dz
    return T


def fk(q_rad) -> np.ndarray:
    """Return 4x4 homogeneous transform of tool0 in base_link frame (meters)."""
    T = np.eye(4, dtype=float)
    for (axis, tz), q in zip(CHAIN, q_rad):
        T = T @ _trans_z(tz)
        T = T @ (_rot_z(q) if axis == "z" else _rot_y(q))
    return T @ _trans_z(TCP_TZ)


def _pose_error(T_cur: np.ndarray, T_tgt: np.ndarray) -> np.ndarray:
    pos_err = T_tgt[:3, 3] - T_cur[:3, 3]
    # Rotation vector approximation via skew-symmetric difference
    R_err = T_tgt[:3, :3] @ T_cur[:3, :3].T
    rot_err = 0.5 * np.array([
        R_err[2, 1] - R_err[1, 2],
        R_err[0, 2] - R_err[2, 0],
        R_err[1, 0] - R_err[0, 1],
    ])
    return np.concatenate([pos_err, rot_err])


def _numerical_jacobian(q: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    J = np.zeros((6, 6), dtype=float)
    T0 = fk(q)
    for i in range(6):
        dq = np.zeros(6)
        dq[i] = eps
        Ti = fk(q + dq)
        J[:3, i] = (Ti[:3, 3] - T0[:3, 3]) / eps
        R_diff = Ti[:3, :3] @ T0[:3, :3].T
        J[3:, i] = 0.5 * np.array([
            R_diff[2, 1] - R_diff[1, 2],
            R_diff[0, 2] - R_diff[2, 0],
            R_diff[1, 0] - R_diff[0, 1],
        ]) / eps
    return J


def ik_dls(T_target: np.ndarray, q_init=None, max_iter: int = 200, damping: float = 0.03,
           pos_tol: float = 1e-4, rot_tol: float = 1e-3):
    """Damped Least-Squares IK with joint limits. Returns (q_sol, converged, pos_err_mm, rot_err_deg)."""
    q = np.zeros(6, dtype=float) if q_init is None else np.array(q_init, dtype=float)
    for _ in range(max_iter):
        T_cur = fk(q)
        err = _pose_error(T_cur, T_target)
        pos_e = float(np.linalg.norm(err[:3]))
        rot_e = float(np.linalg.norm(err[3:]))
        if pos_e < pos_tol and rot_e < rot_tol:
            return q, True, pos_e * 1000.0, math.degrees(rot_e)
        J = _numerical_jacobian(q)
        JJt = J @ J.T + (damping ** 2) * np.eye(6)
        dq = J.T @ np.linalg.solve(JJt, err)
        q = q + dq
        for i, (lo, hi) in enumerate(LIMITS_RAD):
            q[i] = max(lo, min(hi, q[i]))
    T_cur = fk(q)
    err = _pose_error(T_cur, T_target)
    return q, False, float(np.linalg.norm(err[:3])) * 1000.0, math.degrees(float(np.linalg.norm(err[3:])))


def run_simulation_tests(n_trials: int = 25, seed: int = 42):
    rng = random.Random(seed)
    print("=== 6-DOF FK/IK SIMULATION VERIFICATION ===")
    print(f"Home TCP (mm): {(fk([0]*6)[:3, 3] * 1000).round(2).tolist()}  (expected [0, 0, 795.0])")

    # Stepper resolution check (1.8 deg full step, 16x microstep = 3200 microsteps/rev)
    ratios = {"A1": 10, "A2": 20, "A3": 10, "A4": 5, "A5": 5, "A6": 4}
    r_arm = 0.280 + 0.250 + 0.100  # 630 mm max reach from A2
    a2_deg_per_ustep = 360.0 / (3200.0 * ratios["A2"])
    tcp_mm_per_a2_ustep = r_arm * 1000.0 * math.radians(a2_deg_per_ustep)
    print(f"A2 theoretical angular step (1/16 ustep, 20:1): {a2_deg_per_ustep:.5f} deg -> {tcp_mm_per_a2_ustep:.4f} mm at max reach")
    print(f"(Mechanical backlash + 3D-print flex must be < {1.0 - tcp_mm_per_a2_ustep:.3f} mm to hold ±1 mm repeatability)")

    passed = 0
    max_pos_err = 0.0
    max_rot_err = 0.0
    for _ in range(n_trials):
        q_true = [math.radians(rng.uniform(lo * 0.7, hi * 0.7)) for lo, hi in LIMITS_DEG]
        T_tgt = fk(q_true)
        q_init = [q + math.radians(rng.uniform(-12.0, 12.0)) for q in q_true]
        _, ok, pe, re = ik_dls(T_tgt, q_init=q_init)
        max_pos_err = max(max_pos_err, pe)
        max_rot_err = max(max_rot_err, re)
        if ok:
            passed += 1

    print(f"IK trials passed: {passed}/{n_trials} | max_pos_err={max_pos_err:.4f} mm | max_rot_err={max_rot_err:.4f} deg")
    return passed == n_trials


if __name__ == "__main__":
    ok = run_simulation_tests()
    raise SystemExit(0 if ok else 1)
