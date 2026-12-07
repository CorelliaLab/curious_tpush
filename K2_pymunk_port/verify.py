#!/usr/bin/env python3
"""K2 Kill Criterion Verification Harness — Standard Chipmunk2D (pymunk) Push-T.

Pre-registered Kill Criterion K2 (Curious Manipulator Survey, Sec. 6.2):
  - Standard PushT-v0 physics (Chipmunk2D 7.0.3, damping=0.0, 512x512, k_p=100, k_v=20, 10 Hz)
  - Strict 95% Shapely polygon coverage success criterion (> 0.95) within 300 steps/episode
  - ZERO demonstrations, ZERO neural networks, ZERO wrench sensor, ZERO shape/coverage oracle
  - Kill condition: total environment steps > 200,000 OR strict 95% success < 50%
"""

import json
import math
import os
import re
import sys
import time
import numpy as np

from pusht_chipmunk_env import PushTChipmunkEnv
from agent import CuriousPushTAgent


# ============================================================================
# 1. Automated Static Leak Guard on K2_pymunk_port/agent.py
# ============================================================================
def run_static_leak_guard():
    agent_path = os.path.join(os.path.dirname(__file__), "agent.py")
    with open(agent_path, "r", encoding="utf-8") as f:
        src = f.read()

    # Strip docstrings & single-line comments so prose does not false-trigger
    code_only = re.sub(r'"""[\s\S]*?"""', "", src)
    code_only = re.sub(r"'''[\s\S]*?'''", "", code_only)
    code_only = re.sub(r"#[^\n]*", "", code_only)

    forbidden = [
        ("shapely", r"\bshapely\b"),
        ("TEE_VERTS (shape geometry)", r"\bTEE_VERTS\w*\b"),
        ("coverage / get_coverage (oracle)", r"\b(get_coverage|coverage)\b"),
        ("_goal_geom / _block_to_shapely", r"\b(_goal_geom|_block_to_shapely)\b"),
        ("block_cog / center_of_gravity", r"\b(block_cog|center_of_gravity)\b"),
        ("n_contacts (contact oracle)", r"\bn_contacts\b"),
        ("PushTChipmunkEnv / Chipmunk C lib", r"\b(PushTChipmunkEnv|_LIB|cpBody|cpSpace|cpShape)\w*\b"),
    ]
    violations = [name for name, pat in forbidden if re.search(pat, code_only)]
    if violations:
        print("STATIC LEAK GUARD FAILED! Forbidden references in agent.py:", ", ".join(violations))
        sys.exit(1)
    print("STATIC LEAK GUARD PASSED: 0 occurrences of shapely, TEE_VERTS, coverage, block_cog, n_contacts, or Chipmunk internals in agent.py.")


def eval_agent(env, agent, eval_seeds, record_first_n=0):
    succs, max_covs, final_covs, lengths = [], [], [], []
    recordings = []
    for idx, sd in enumerate(eval_seeds):
        obs, info = env.reset(seed=int(sd))
        agent.reset_episode()
        max_cov = info["coverage"]
        traj = []
        if idx < record_first_n:
            traj.append([round(float(x), 2) for x in obs] + [round(float(info["coverage"]), 4)])

        term = False
        for s in range(env.MAX_EPISODE_STEPS):
            act = agent.act(obs, info["goal_pose"], eval_mode=True)
            next_obs, _r, term, trunc, info = env.step(act)
            # Online learning continues safely during evaluation (or could be frozen — counted in total steps)
            agent.observe_transition(obs, act, next_obs, info["goal_pose"])
            obs = next_obs
            if info["coverage"] > max_cov:
                max_cov = info["coverage"]
            if idx < record_first_n:
                traj.append([round(float(x), 2) for x in obs] + [round(float(info["coverage"]), 4)])
            if term or trunc:
                break

        succs.append(1 if term else 0)
        max_covs.append(max_cov)
        final_covs.append(info["coverage"])
        lengths.append(s + 1)
        if idx < record_first_n:
            recordings.append({
                "seed": int(sd),
                "success": bool(term),
                "max_cov": round(float(max_cov), 4),
                "steps": int(s + 1),
                "frames": traj,
            })

    return {
        "success_rate": float(np.mean(succs)),
        "avg_max_cov": float(np.mean(max_covs)),
        "avg_final_cov": float(np.mean(final_covs)),
        "avg_steps": float(np.mean(lengths)),
        "n_episodes": len(eval_seeds),
        "recordings": recordings,
    }


def main():
    t0 = time.time()
    run_static_leak_guard()

    env = PushTChipmunkEnv(damping=0.0, friction=1.0)
    agent = CuriousPushTAgent(seed=42, explore_steps=1500)

    # Phase 1: Pure zero-demo online exploration & learning (15 episodes, <= 4,500 env steps!)
    print("\n--- Phase 1: Zero-Demo Online Exploration & Limit-Surface Learning ---")
    train_succs = []
    for ep in range(15):
        obs, info = env.reset(seed=100 + ep)
        agent.reset_episode()
        max_cov = info["coverage"]
        term = False
        for s in range(env.MAX_EPISODE_STEPS):
            act = agent.act(obs, info["goal_pose"], eval_mode=False)
            next_obs, _r, term, trunc, info = env.step(act)
            agent.observe_transition(obs, act, next_obs, info["goal_pose"])
            obs = next_obs
            if info["coverage"] > max_cov:
                max_cov = info["coverage"]
            if term or trunc:
                break
        train_succs.append(1 if term else 0)
        if ep in (0, 4, 5, 9, 14):
            print(
                f"  Train ep {ep+1:2d} | cum_steps={agent.total_steps:5d} | affs={len(agent.affordances):2d} "
                f"| rls_updates={agent.model.n_updates:4d} | skills={len(agent.skills):2d} "
                f"| max_cov={max_cov:.4f} | succ={term} | len={s+1}"
            )

    steps_before_eval = agent.total_steps

    # Phase 2: Held-out 50-episode evaluation on standard stationary PushT-v0 (strict > 0.95 coverage)
    print("\n--- Phase 2: 50 Held-Out Evaluation Episodes (Standard PushT-v0, >95% Overlap) ---")
    eval_seeds = list(range(5000, 5050))
    ev = eval_agent(env, agent, eval_seeds, record_first_n=8)
    print(
        f"  Stationary PushT-v0 (50 eps): Strict >95% Success = {100.0 * ev['success_rate']:.1f}% "
        f"| Avg Max Coverage = {ev['avg_max_cov']:.4f} | Avg Steps = {ev['avg_steps']:.1f} "
        f"| Train Steps = {steps_before_eval} | Total Steps (incl. eval) = {agent.total_steps}"
    )

    # Phase 3 (Bonus): Live Physics Shift — Abruptly shift hidden CoG from (0, 45) to (0, 85) ("Heavy Stem")!
    print("\n--- Phase 3 (Bonus): Live Hidden-CoG Shift Stress Test (CoG (0,45) -> (0,85), 20 eps) ---")
    env_shift = PushTChipmunkEnv(damping=0.0, friction=1.0, block_cog=(0.0, 85.0))
    ev_shift = eval_agent(env_shift, agent, list(range(7000, 7020)), record_first_n=4)
    print(
        f"  Shifted CoG (0,85) (20 eps): Strict >95% Success = {100.0 * ev_shift['success_rate']:.1f}% "
        f"| Avg Max Coverage = {ev_shift['avg_max_cov']:.4f} | Avg Steps = {ev_shift['avg_steps']:.1f}"
    )

    # Kill Criterion K2 Verdict
    pass_steps = steps_before_eval <= 200_000 and agent.total_steps <= 200_000
    pass_succ = ev["success_rate"] >= 0.50
    verdict = "PASS" if (pass_steps and pass_succ) else "KILL"
    print("\n============================================================================================")
    print(f"K2 KILL CRITERION VERDICT: [{verdict}]  (elapsed {time.time() - t0:.1f}s)")
    print(f"  Total Steps <= 200,000 : {agent.total_steps:,} (train={steps_before_eval:,}) -> {'PASS' if pass_steps else 'FAIL'}")
    print(f"  Strict >95% Success >= 50%: {100.0 * ev['success_rate']:.1f}% (avg max cov {ev['avg_max_cov']:.4f}) -> {'PASS' if pass_succ else 'FAIL'}")
    print("============================================================================================")

    # Save replay data + learned touch map for interactive GitHub Pages viewer
    solid_cells = []
    ys, xs = np.where(agent.bump_grid >= 0.28)
    for y, x in zip(ys, xs):
        lx, ly = agent._cell_to_loc(int(x), int(y))
        solid_cells.append([round(lx, 1), round(ly, 1), round(float(agent.bump_grid[y, x]), 2)])

    aff_export = [
        {
            "rx": round(a["rx"], 1), "ry": round(a["ry"], 1),
            "nx": round(a["nx"], 3), "ny": round(a["ny"], 3),
            "hits": int(a["hits"]),
        }
        for a in agent.affordances
    ]

    out = {
        "verdict": verdict,
        "train_steps": int(steps_before_eval),
        "total_steps": int(agent.total_steps),
        "stationary_50ep": {k: v for k, v in ev.items() if k != "recordings"},
        "shifted_cog_20ep": {k: v for k, v in ev_shift.items() if k != "recordings"},
        "learned_solid_cells": solid_cells,
        "learned_affordances": aff_export,
        "rls_updates": int(agent.model.n_updates),
        "skills_count": int(len(agent.skills)),
        "stationary_replays": ev["recordings"],
        "shifted_replays": ev_shift["recordings"],
    }
    out_path = os.path.join(os.path.dirname(__file__), "replays.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f)
    print(f"Saved interactive replay bundle to {out_path} ({os.path.getsize(out_path) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
