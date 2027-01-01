#!/usr/bin/env python3
"""NOVA-X 6-DOF Kinematics & Multi-Start Damped Least-Squares IK Verifier."""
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

CHAIN = [
    ("z", 0.090),
    ("y", 0.075),
    ("y", 0.280),
    ("z", 0.090),
    ("y", 0.160),
    ("z", 0.070),
]
TCP_TZ = 0.030


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float)


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], dtype=float)


def _tz(dz):
    T = np.eye(4, dtype=float)
    T[2, 3] = dz
    return T


def fk_tcp(q_rad) -> np.ndarray:
    T = np.eye(4, dtype=float)
    for (ax, dz), q in zip(CHAIN, q_rad):
        T = T @ _tz(dz) @ (_rz(q) if ax == "z" else _ry(q))
    return T @ _tz(TCP_TZ)


def _rot_err(R_cur: np.ndarray, R_tgt: np.ndarray) -> np.ndarray:
    Re = R_tgt @ R_cur.T
    tr = max(-1.0, min(3.0, float(np.trace(Re))))
    angle = math.acos(max(-1.0, min(1.0, 0.5 * (tr - 1.0))))
    if angle < 1e-7:
        return np.zeros(3)
    axis = np.array([Re[2, 1] - Re[1, 2], Re[0, 2] - Re[2, 0], Re[1, 0] - Re[0, 1]])
    norm = np.linalg.norm(axis)
    return (axis / norm) * angle if norm > 1e-9 else np.zeros(3)


def ik_solve(T_target: np.ndarray, q_seed=None, max_iter: int = 340, lam: float = 0.02):
    seeds = [np.zeros(6) if q_seed is None else np.array(q_seed, dtype=float), np.zeros(6)]
    rng = np.random.default_rng(7)
    for _ in range(6):
        seeds.append(np.array([rng.uniform(lo * 0.65, hi * 0.65) for lo, hi in LIMITS_RAD]))

    best = None
    for s in seeds:
        q = s.copy()
        for _ in range(max_iter):
            Tc = fk_tcp(q)
            err = np.concatenate([T_target[:3, 3] - Tc[:3, 3], _rot_err(Tc[:3, :3], T_target[:3, :3])])
            pe = float(np.linalg.norm(err[:3]))
            re = float(np.linalg.norm(err[3:]))
            if pe < 5e-5 and re < 5e-4:
                return q, True, pe * 1000.0, math.degrees(re)
            J = np.zeros((6, 6))
            eps = 1e-6
            for i in range(6):
                dq = np.zeros(6); dq[i] = eps
                Ti = fk_tcp(q + dq)
                J[:3, i] = (Ti[:3, 3] - Tc[:3, 3]) / eps
                J[3:, i] = _rot_err(Tc[:3, :3], Ti[:3, :3]) / eps
            dq = J.T @ np.linalg.solve(J @ J.T + (lam ** 2) * np.eye(6), err)
            q = np.clip(q + dq, [a for a, _ in LIMITS_RAD], [b for _, b in LIMITS_RAD])
        Tc = fk_tcp(q)
        pe = float(np.linalg.norm(T_target[:3, 3] - Tc[:3, 3])) * 1000.0
        re = math.degrees(float(np.linalg.norm(_rot_err(Tc[:3, :3], T_target[:3, :3]))))
        if best is None or pe < best[2]:
            best = (q, pe < 0.1 and re < 0.05, pe, re)
    return best


if __name__ == "__main__":
    rng = random.Random(2027)
    ok_cnt = 0
    max_pe, max_re = 0.0, 0.0
    N = 50
    for _ in range(N):
        qt = [math.radians(rng.uniform(lo * 0.75, hi * 0.75)) for lo, hi in LIMITS_DEG]
        Tt = fk_tcp(qt)
        qs = [q + math.radians(rng.uniform(-20.0, 20.0)) for q in qt]
        _, ok, pe, re = ik_solve(Tt, q_seed=qs)
        ok_cnt += int(ok)
        max_pe = max(max_pe, pe)
        max_re = max(max_re, re)
    print(f"NOVA-X Home TCP (mm): {(fk_tcp([0]*6)[:3, 3] * 1000).round(2).tolist()}")
    print(f"NOVA-X IK 50-pose benchmark: {ok_cnt}/{N} converged | max_pos_err={max_pe:.5f} mm | max_rot_err={max_re:.5f} deg")
    raise SystemExit(0 if ok_cnt == N else 1)
