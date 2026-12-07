#!/usr/bin/env python3
"""
Synthesizes calm, clear, Disney-Research-style voiceover narration segments
using Microsoft Neural TTS (en-US-BrianNeural at -6% speaking rate) and writes
exact PyAV-measured segment durations into /tmp/curious_vo/manifest.json.
"""
import asyncio
import json
import sys
import time
from pathlib import Path
import av
import edge_tts

VOICE = "en-US-BrianNeural"
RATE = "-6%"

SEGMENTS = [
    (
        "seg01_intro",
        "Most modern robotic manipulation relies on one of two extremes: hundreds of human demonstrations, or millions of steps of reinforcement learning. In this open perspective, we set out to explore a quieter third path—a small, transparent controller that learns to push unknown objects by coaching and touch alone.",
    ),
    (
        "seg02_coach_start",
        "First, learning by coaching instead of from examples. The pusher starts completely blind—with no shape model, no contact force sensor, and no knowledge of which pad gives reward.",
    ),
    (
        "seg03_coach_touch",
        "A five-chapter adaptive coach begins with simple one-tap setups and gradually raises the difficulty. As the pusher bumps the block, it carves free space and paints its own local touch map—shown on the right—turning reliable edges into memorized push spots, while a Focus dial gently slows down pushes for fine alignment.",
    ),
    (
        "seg04_shapes",
        "Next, to verify the controller did not secretly overfit to the T-block, we swapped in four unfamiliar shapes—L, C, U, and I—with zero changes to the agent code. Starting from a blank map, every unseen shape built its own touch silhouette and solved both the curriculum and sudden physics changes.",
    ),
    (
        "seg05_memory_ctx",
        "Third, what happens when physics suddenly breaks? In our previous study, Mode Switch G, saving past models on a shelf lost to a single fast continuous learner because simple two-D motion was too easy to relearn.",
    ),
    (
        "seg06_memory_race",
        "Here, the result flips. On identical physics shifts—moving from a normal block to shifted weights and slippery ice—the single fast learner on the right is repeatedly eroded by noisy contact impacts and stalls out. On the left, freezing mature physics cards and spawning new ones under surprise keeps solving cleanly.",
    ),
    (
        "seg07_k2_setup",
        "Fourth, we removed the force sensor entirely and ported the core loop to standard dry-friction Chipmunk 2D Push-T at the strict ninety-five percent overlap bar—observing only five-dimensional state.",
    ),
    (
        "seg08_k2_result",
        "With zero demonstrations and zero neural networks, it reached eighty percent success completely frozen after five thousand six hundred steps, and eighty-eight percent online—compared to zero percent for standard online reinforcement learning after four million steps.",
    ),
    (
        "seg09_honest_kills",
        "Just as important are the pieces that did not hold up. Across five hundred sixteen held-out runs, our frustration escape fix failed to beat our earlier baseline, reconsolidation proved redundant, and compiled multi-step skill macros stayed statistically neutral.",
    ),
    (
        "seg10_outro",
        "What survived is a lean three-pillar core: touch-built geometry, frozen multi-slot physics memory, and boredom-focus homeostasis. Every live simulation, leak guard, paper, and raw result is open online—so you can try it and evaluate it for yourself.",
    ),
]


async def synth_one(text, out_mp3):
    for attempt in range(5):
        try:
            comm = edge_tts.Communicate(text, voice=VOICE, rate=RATE)
            await comm.save(str(out_mp3))
            if out_mp3.exists() and out_mp3.stat().st_size > 2000:
                return
        except Exception as e:
            print(f"  retry {attempt + 1} for {out_mp3.name}: {e}")
        await asyncio.sleep(2.0 + attempt * 1.5)
    raise RuntimeError(f"Failed to synthesize {out_mp3.name} after 5 attempts")


def measure_duration(mp3_path):
    with av.open(str(mp3_path)) as c:
        st = c.streams.audio[0]
        total = sum(f.samples for f in c.decode(audio=0))
        return total / float(st.rate)


async def main():
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/curious_vo")
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"voice": VOICE, "rate": RATE, "segments": []}
    total_dur = 0.0
    for sid, text in SEGMENTS:
        mp3 = out_dir / f"{sid}.mp3"
        if not (mp3.exists() and mp3.stat().st_size > 2000):
            print(f"Synthesizing {sid}...")
            await synth_one(text, mp3)
            await asyncio.sleep(0.9)  # polite pacing
        dur = measure_duration(mp3)
        total_dur += dur
        manifest["segments"].append({"id": sid, "file": str(mp3), "duration": round(dur, 3), "text": text})
        print(f"  {sid}: {dur:.2f} s")
    manifest["total_speech_sec"] = round(total_dur, 3)
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"All {len(SEGMENTS)} segments ready ({total_dur:.1f} s total speech) -> {out_dir / 'manifest.json'}")


if __name__ == "__main__":
    asyncio.run(main())
