"""
AstroGuard Fine-Tuning Data Preparation
========================================
This script prepares training data for fine-tuning a risk assessment model
on historical space weather events and their documented outcomes.

Usage:
  python -m utils.prepare_finetune --output data/finetune_dataset.jsonl

The dataset format is compatible with Groq/OpenAI fine-tuning APIs.
"""
import json
import argparse
from pathlib import Path

# ─── Curated training examples ────────────────────────────────────────────────
# Each example: system prompt + solar conditions → expert risk assessment
# Sourced from historical NOAA event archives and documented satellite anomalies.

TRAINING_EXAMPLES = [
    {
        "system": "You are an expert space weather risk assessor for satellite operations. Given solar conditions and a mission profile, output a structured JSON risk assessment.",
        "user": """Mission: LEO Earth observation at 520 km, 98° inclination
Solar conditions: Kp=8.3 (severe storm G4), X2.1 flare (R3), solar wind 850 km/s, Bz=-18 nT southward
Assess risk dimensions.""",
        "assistant": json.dumps({
            "radiation": {"score": 8, "level": "high", "rationale": "X2.1 flare produces R3 radio blackout and elevated proton flux. Polar LEO at 98° is directly exposed to solar energetic particles through polar cusp."},
            "atmospheric_drag": {"score": 9, "level": "critical", "rationale": "G4 geomagnetic storm severely heats thermosphere. At 520 km, density increase of 5-20x expected. Orbit will decay significantly faster — estimate 50-200% increase in drag."},
            "communications": {"score": 7, "level": "high", "rationale": "R3 radio blackout causes HF communication outage on sunlit hemisphere. S-band uplink degraded. GPS corrections unreliable for 1-2 hours post-flare."},
            "navigation_gps": {"score": 8, "level": "high", "rationale": "G4 storm induces ionospheric scintillation S3-S4 at polar latitudes. GPS position errors 5-20 m expected. Dual-frequency receivers reduce but don't eliminate error."},
            "power_systems": {"score": 6, "level": "moderate", "rationale": "Solar array current output may fluctuate ±5% during energetic particle bombardment. No immediate threat but monitor battery state of charge."},
            "overall_score": 8,
            "overall_level": "high",
            "immediate_actions": ["Increase attitude control deadband to reduce reaction wheel stress", "Suspend high-precision GPS-dependent maneuvers for 6 hours", "Enable enhanced radiation monitoring on all processors", "Prepare for increased drag — schedule station-keeping burn within 24 hours"]
        }, indent=2),
    },
    {
        "system": "You are an expert space weather risk assessor for satellite operations. Given solar conditions and a mission profile, output a structured JSON risk assessment.",
        "user": """Mission: GEO communications satellite at 35,786 km, 0° inclination
Solar conditions: Kp=3.2 (quiet), B-class flare, solar wind 380 km/s, Bz=+4 nT northward
Assess risk dimensions.""",
        "assistant": json.dumps({
            "radiation": {"score": 2, "level": "low", "rationale": "B-class flare is near background level. No significant proton enhancement. GEO is outside radiation belts for SPE purposes."},
            "atmospheric_drag": {"score": 1, "level": "low", "rationale": "GEO orbit experiences negligible atmospheric drag regardless of solar activity. Not applicable."},
            "communications": {"score": 1, "level": "low", "rationale": "B-class flare causes negligible radio interference. All frequency bands operating normally."},
            "navigation_gps": {"score": 1, "level": "low", "rationale": "GEO satellites do not use GPS. Onboard ephemeris and ranging unaffected. Quiet ionosphere."},
            "power_systems": {"score": 2, "level": "low", "rationale": "Quiet geomagnetic conditions. No enhanced electron flux. Deep dielectric charging risk minimal. Solar arrays at nominal efficiency."},
            "overall_score": 1,
            "overall_level": "low",
            "immediate_actions": ["No immediate action required", "Routine monitoring continues", "Next assessment recommended in 24 hours"]
        }, indent=2),
    },
    {
        "system": "You are an expert space weather risk assessor for satellite operations. Given solar conditions and a mission profile, output a structured JSON risk assessment.",
        "user": """Mission: MEO navigation satellite at 20,200 km, 55° inclination (GPS-like orbit)
Solar conditions: Kp=5.8 (minor to moderate storm G1-G2), M5.3 flare (R2), solar wind 620 km/s, Bz=-8 nT, 2 CMEs recorded past 3 days
Assess risk dimensions.""",
        "assistant": json.dumps({
            "radiation": {"score": 7, "level": "high", "rationale": "MEO at 20,200 km is in the heart of the outer radiation belt. M5.3 flare with possible SPE, combined with two recent CMEs, elevates proton and electron flux significantly. Total ionizing dose rate 2-3x nominal. High SEU risk in exposed electronics."},
            "atmospheric_drag": {"score": 2, "level": "low", "rationale": "MEO altitude experiences negligible atmospheric drag. Storm-induced thermosphere heating has no meaningful effect at 20,200 km."},
            "communications": {"score": 5, "level": "moderate", "rationale": "R2 radio blackout on sunlit side causes moderate HF degradation. L-band uplink (command) may see 1-3 dB noise increase. Post-flare ionospheric phase advance errors affect ranging accuracy."},
            "navigation_gps": {"score": 7, "level": "high", "rationale": "This IS a navigation satellite — the satellite itself contributes to GPS. Its onboard clocks are susceptible to radiation-induced frequency offsets during SPEs. G1-G2 storm degrades user-side GPS by 3-8 meters single-frequency. Ionospheric correction upload latency increases."},
            "power_systems": {"score": 8, "level": "high", "rationale": "MEO is the most radiation-intensive environment. Two recent CMEs likely produced MeV electron enhancement in outer belt — deep dielectric charging risk HIGH. DO NOT power-cycle new circuits. Monitor internal charging monitors. Solar cell degradation accumulating — verify power margins."},
            "overall_score": 7,
            "overall_level": "high",
            "immediate_actions": ["Suspend any non-essential payload operations for 12 hours", "Monitor internal electrostatic discharge indicators continuously", "Verify all processors are in radiation-tolerant operating modes", "Do not perform attitude maneuvers during peak particle flux window (next 4-8 hours)", "Alert ground segment to increased navigation accuracy degradation"]
        }, indent=2),
    },
    {
        "system": "You are an expert space weather risk assessor for satellite operations. Given solar conditions and a mission profile, output a structured JSON risk assessment.",
        "user": """Mission: Crewed spacecraft in LEO at 410 km, 51.6° inclination (ISS-like)
Solar conditions: Kp=9 (extreme storm G5), X9.3 flare (R5), solar wind 1400 km/s, Bz=-25 nT, proton flux 10^5 pfu (S4 radiation storm)
Assess risk dimensions.""",
        "assistant": json.dumps({
            "radiation": {"score": 10, "level": "critical", "rationale": "EXTREME RADIATION EVENT. X9.3 flare combined with S4 solar proton storm. Crew dose rate in unshielded areas may exceed 1 mGy/hr. Immediate crew shelter in most shielded module required. South Atlantic Anomaly passes will be especially hazardous. This is a life-safety event."},
            "atmospheric_drag": {"score": 10, "level": "critical", "rationale": "G5 storm at this intensity will increase 410 km atmospheric density by 10-100x. ISS orbit will decay at 3-10x normal rate. Emergency reboost must be planned within 6-12 hours. Failure to reboost risks uncontrolled reentry within days to weeks."},
            "communications": {"score": 9, "level": "critical", "rationale": "R5 blackout — complete HF communication loss on sunlit hemisphere for hours to days. Ku-band and S-band links will suffer severe scintillation. Communication windows may drop to <50% availability. Emergency backup frequencies must be pre-positioned."},
            "navigation_gps": {"score": 9, "level": "critical", "rationale": "G5 storm causes GPS failure across large regions. Position errors >50 meters for single-frequency. Rendezvous operations must be suspended. If docking approach was in progress — abort and hold at safe distance."},
            "power_systems": {"score": 8, "level": "high", "rationale": "Solar arrays experiencing direct X-ray and particle bombardment. Current output may spike then degrade. Battery system must absorb transients. Particle-induced latch-up risk in unprotected electronics — minimize non-essential power loads immediately."},
            "overall_score": 10,
            "overall_level": "critical",
            "immediate_actions": ["IMMEDIATE: Move crew to most shielded module (Node 1 / Columbus for ISS)", "IMMEDIATE: Suspend all EVA operations — any ongoing EVA must return NOW", "Abort any rendezvous or docking approach", "Contact ground for emergency reboost burn authority", "Switch all non-essential systems to safe mode", "Activate emergency communication plan with UHF backup frequencies", "Log crew radiation doses — medical officer on standby"]
        }, indent=2),
    },
]


def build_finetune_dataset(output_path: str):
    """Convert training examples to JSONL fine-tuning format."""
    lines = []
    for ex in TRAINING_EXAMPLES:
        record = {
            "messages": [
                {"role": "system", "content": ex["system"]},
                {"role": "user", "content": ex["user"]},
                {"role": "assistant", "content": ex["assistant"]},
            ]
        }
        lines.append(json.dumps(record))

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        f.write("\n".join(lines))

    print(f"Wrote {len(lines)} training examples to {output_path}")
    print("\nTo fine-tune via OpenAI API:")
    print("  openai api fine_tuning.jobs.create -t data/finetune_dataset.jsonl -m gpt-3.5-turbo")
    print("\nTo fine-tune via Groq (when available):")
    print("  See https://console.groq.com/docs/fine-tuning")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/finetune_dataset.jsonl")
    args = parser.parse_args()
    build_finetune_dataset(args.output)
