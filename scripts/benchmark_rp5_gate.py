#!/usr/bin/env python3
"""
Black-box RP5 Benchmark Gate.

Captures SurfaceFlinger --timestats, frame pacing (Avg FPS, 1% Low, p99 ms,
>16.67 ms / >33.3 ms hitches), PSO compile stalls, audio xruns, CPU vs. GPU
split, PSS memory delta, and thermal/clock drift across a timed run or soak,
and emits a compact 5-line scorecard. Never dumps raw logs.
"""

from __future__ import annotations

import argparse
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import time

DEFAULT_ADB = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "platform-tools",
    "adb.exe" if sys.platform == "win32" else "adb",
)


def find_adb() -> str:
    return DEFAULT_ADB if os.path.exists(DEFAULT_ADB) else (shutil.which("adb") or "adb")


def run_adb(adb: str, serial: str, args: list[str], timeout: float = 15.0) -> str:
    cmd = [adb, "-s", serial] + args
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return proc.stdout


def detect_serial(adb: str) -> str:
    proc = subprocess.run(
        [adb, "devices"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=10.0,
    )
    for line in proc.stdout.splitlines()[1:]:
        parts = line.strip().split()
        if len(parts) >= 2 and parts[1] == "device":
            return parts[0]
    raise RuntimeError("No ready ADB device found via 'adb devices'.")


def detect_foreground_package(adb: str, serial: str) -> str | None:
    out = run_adb(adb, serial, ["shell", "dumpsys window | grep -E 'mCurrentFocus|mFocusedApp'"])
    m = re.search(r"([a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)+)/", out)
    return m.group(1) if m else None


def read_pss_mb(adb: str, serial: str, pkg: str) -> float | None:
    if not pkg:
        return None
    out = run_adb(adb, serial, ["shell", f"dumpsys meminfo {pkg} | grep -E 'TOTAL PSS:|TOTAL:'"])
    m = re.search(r"TOTAL(?:\s+PSS)?:\s+(\d+)", out)
    if m:
        return int(m.group(1)) / 1024.0
    return None


def sample_sysfs(adb: str, serial: str) -> dict[str, float]:
    script = (
        "max_t=0; "
        "for z in /sys/class/thermal/thermal_zone*/temp; do "
        "  v=$(cat $z 2>/dev/null); "
        "  if [ -n \"$v\" ] && [ \"$v\" -gt \"$max_t\" ] 2>/dev/null; then max_t=$v; fi; "
        "done; "
        "cpu_p=$(cat /sys/devices/system/cpu/cpu7/cpufreq/scaling_cur_freq 2>/dev/null || echo 0); "
        "gpu=$(cat /sys/class/kgsl/kgsl-3d0/devfreq/cur_freq 2>/dev/null || echo 0); "
        "echo \"TEMP=$max_t CPU7=$cpu_p GPU=$gpu\""
    )
    out = run_adb(adb, serial, ["shell", script])
    res: dict[str, float] = {}
    for key, div in (("TEMP", 1000.0), ("CPU7", 1000.0), ("GPU", 1000000.0)):
        m = re.search(rf"{key}=(\d+)", out)
        if m and int(m.group(1)) > 0:
            res[key] = int(m.group(1)) / div
    return res


def parse_timestats(raw: str) -> dict[str, float]:
    stats: dict[str, float] = {}
    m_fps = re.search(r"averageFPS\s*=\s*([0-9.]+)", raw)
    if m_fps:
        stats["sf_fps"] = float(m_fps.group(1))
    m_frames = re.search(r"totalFrames\s*=\s*(\d+)", raw)
    if m_frames:
        stats["sf_frames"] = float(m_frames.group(1))
    m_missed = re.search(r"missedFrames\s*=\s*(\d+)", raw)
    if m_missed:
        stats["sf_missed"] = float(m_missed.group(1))
    m_p2p = re.search(r"totalP2PTime\s*=\s*(\d+)\s*ms", raw)
    if m_p2p and int(m_p2p.group(1)) > 0 and "sf_frames" in stats and "sf_fps" not in stats:
        stats["sf_fps"] = stats["sf_frames"] * 1000.0 / float(m_p2p.group(1))
    m_fd = re.search(r"averageFrameDuration\s*=\s*([0-9.]+)\s*ms", raw)
    if m_fd:
        stats["sf_app_ms"] = float(m_fd.group(1))
    m_re = re.search(r"averageRenderEngineTiming\s*=\s*([0-9.]+)\s*ms", raw)
    if m_re:
        stats["sf_re_ms"] = float(m_re.group(1))
    # Present-to-present histogram buckets (ms)
    p2p_m = re.search(
        r"(?:presentToPresent|present2present)\s+histogram is[^\n]*\n([^\n]+)",
        raw,
    )
    if p2p_m:
        pairs = re.findall(r"(\d+)ms=(\d+)", p2p_m.group(1))
        total = sum(int(c) for _, c in pairs)
        over16 = sum(int(c) for b, c in pairs if int(b) > 16)
        over33 = sum(int(c) for b, c in pairs if int(b) > 33)
        if total > 0:
            stats["sf_p2p_total"] = float(total)
            stats["sf_over16"] = float(over16)
            stats["sf_over33"] = float(over33)
            target_rank = math.ceil(total * 0.99)
            cum = 0
            p99_b = 0.0
            for b, c in sorted(((int(b), int(c)) for b, c in pairs), key=lambda x: x[0]):
                cum += c
                if cum >= target_rank:
                    p99_b = float(b)
                    break
            stats["sf_p99_ms"] = p99_b
    return stats


def percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = (len(sorted_vals) - 1) * (pct / 100.0)
    lo = int(math.floor(idx))
    hi = int(math.ceil(idx))
    if lo == hi:
        return sorted_vals[lo]
    frac = idx - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def parse_logcat(raw: str) -> dict[str, object]:
    frame_times: list[float] = []
    rest_times: list[float] = []
    d3d_times: list[float] = []
    rhi_times: list[float] = []
    pb_times: list[float] = []
    present_times: list[float] = []
    gpu_times: list[float] = []
    pso_count = 0
    pso_max_ms = 0.0
    audio_xruns = 0
    faults = 0

    for line in raw.splitlines():
        if "[SWAP]" in line:
            m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*ms", line)
            if m:
                frame_times.append(float(m.group(1)))
        if "[PERF]" in line and "ms" in line:
            m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*ms", line)
            if m:
                frame_times.append(float(m.group(1)))
        if "[HLE-D3D8] swap timing" in line:
            m = re.search(r"rest of frame\s+([0-9.]+)\s*ms", line)
            if m:
                rest_times.append(float(m.group(1)))
        if "host present" in line and "[HLE-D3D8]" in line:
            m = re.search(r"host present\s+([0-9.]+)\s*ms", line)
            if m:
                present_times.append(float(m.group(1)))
        if "[D3D8-PROF]" in line:
            m = re.search(
                r"conv\s+([0-9.]+)\s*ms,\s*shaders\s+([0-9.]+)\s*ms,\s*place2d\s+([0-9.]+)\s*ms,\s*states\s+([0-9.]+)\s*ms,\s*rhi_draw\s+([0-9.]+)\s*ms",
                line,
            )
            if m:
                d3d_times.append(
                    float(m.group(1)) + float(m.group(2)) + float(m.group(3)) + float(m.group(4))
                )
                rhi_times.append(float(m.group(5)))
        if "[HLE-PROF]" in line and "pb_sync" in line:
            m = re.search(r"pb_sync\s+([0-9.]+)\s*ms", line)
            if m:
                pb_times.append(float(m.group(1)))
        if re.search(r"vkCreateGraphicsPipelines|PSO|pipeline compile|shader compile", line, re.IGNORECASE):
            pso_count += 1
            m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*ms", line)
            if m:
                pso_max_ms = max(pso_max_ms, float(m.group(1)))
        if re.search(r"\bxrun\b|underrun|AudioTrack.*overflow|AAudio.*xrun", line, re.IGNORECASE):
            m = re.search(r"xrun(?:s)?[=:\s]+(\d+)", line, re.IGNORECASE)
            audio_xruns += int(m.group(1)) if m else 1
        if "[AUDIO] health" in line:
            m = re.search(r"refused\s+(\d+)", line)
            if m:
                audio_xruns += int(m.group(1))
        if re.search(r"SIGSEGV|SIGABRT|FATAL EXCEPTION|\[FAULT\]", line):
            faults += 1

    guest_cpu_times: list[float] = []
    if rest_times and d3d_times and rhi_times:
        n = min(len(rest_times), len(d3d_times), len(rhi_times))
        for i in range(n):
            pb_v = pb_times[i] if i < len(pb_times) else 0.0
            pr_v = present_times[i] if i < len(present_times) else 0.0
            guest_cpu_times.append(max(0.0, rest_times[i] - d3d_times[i] - rhi_times[i] - pb_v - pr_v))

    return {
        "frame_ms": frame_times,
        "rest_ms": rest_times,
        "cpu_ms": guest_cpu_times,
        "gpu_ms": gpu_times,
        "d3d_ms": d3d_times,
        "rhi_ms": rhi_times,
        "pb_ms": pb_times,
        "present_ms": present_times,
        "pso_count": pso_count,
        "pso_max_ms": pso_max_ms,
        "audio_xruns": audio_xruns,
        "faults": faults,
    }


def format_scorecard(
    pkg: str,
    duration_s: float,
    sf: dict[str, float],
    lc: dict[str, object],
    pss_start: float | None,
    pss_end: float | None,
    therm_start: dict[str, float],
    therm_end: dict[str, float],
) -> list[str]:
    fms: list[float] = lc["frame_ms"]  # type: ignore[assignment]
    rest_l: list[float] = lc["rest_ms"]  # type: ignore[assignment]
    if fms:
        sorted_ms = sorted(fms)
        avg_ms = statistics.mean(sorted_ms)
        avg_fps = 1000.0 / avg_ms if avg_ms > 0 else 0.0
        p99_ms = percentile(sorted_ms, 99.0)
        low_1pct = 1000.0 / p99_ms if p99_ms > 0 else 0.0
        over16 = sum(1 for x in sorted_ms if x > 16.67)
        over33 = sum(1 for x in sorted_ms if x > 33.30)
        pace_str = (
            f"Avg {avg_fps:.1f} FPS ({avg_ms:.2f}ms) | 1% Low {low_1pct:.1f} FPS | "
            f"p99 {p99_ms:.2f}ms | >16.67ms {over16}/{len(sorted_ms)} | >33.3ms {over33}/{len(sorted_ms)}"
        )
    elif "sf_fps" in sf:
        p99_ms = sf.get("sf_p99_ms", 0.0)
        low_1pct = (1000.0 / p99_ms) if p99_ms > 0 else 0.0
        rest_str = f" (work {statistics.mean(rest_l):.2f}ms)" if rest_l else ""
        over16 = int(sf.get("sf_over16", 0))
        over33 = int(sf.get("sf_over33", 0))
        p2p_tot = int(sf.get("sf_p2p_total", 0))
        pace_str = (
            f"Avg {sf['sf_fps']:.1f} FPS{rest_str} | 1% Low {low_1pct:.1f} FPS | "
            f"p99 {p99_ms:.1f}ms | >16.67ms {over16}/{p2p_tot} | >33.3ms {over33}/{p2p_tot}"
        )
    else:
        pace_str = "Avg N/A | 1% Low N/A | p99 N/A (no frame-timing telemetry observed)"

    sf_fps = sf.get("sf_fps")
    sf_frames = int(sf.get("sf_frames", 0))
    sf_missed = int(sf.get("sf_missed", 0))
    sf_str = (
        f"SF {sf_fps:.1f} FPS ({sf_frames}f, missed {sf_missed})"
        if sf_fps is not None
        else "SF N/A"
    )
    if "sf_app_ms" in sf:
        sf_str += f" | AppDur {sf['sf_app_ms']:.2f}ms RE {sf.get('sf_re_ms', 0):.2f}ms"

    cpu_l: list[float] = lc["cpu_ms"]  # type: ignore[assignment]
    d3d_l: list[float] = lc["d3d_ms"]  # type: ignore[assignment]
    rhi_l: list[float] = lc["rhi_ms"]  # type: ignore[assignment]
    pb_l: list[float] = lc["pb_ms"]    # type: ignore[assignment]
    pres_l: list[float] = lc["present_ms"]  # type: ignore[assignment]
    split_parts: list[str] = []
    if cpu_l:
        split_parts.append(f"GuestCPU {statistics.mean(cpu_l):.2f}ms")
    if d3d_l:
        split_parts.append(f"D3D8 {statistics.mean(d3d_l):.2f}ms")
    if pb_l:
        split_parts.append(f"pb_sync {statistics.mean(pb_l):.2f}ms")
    if rhi_l:
        split_parts.append(f"RHI {statistics.mean(rhi_l):.2f}ms")
    if pres_l:
        split_parts.append(f"Present {statistics.mean(pres_l):.2f}ms")
    split_str = " | ".join(split_parts) if split_parts else "CPU/GPU split N/A (enable RECOMP_STAGE_PROFILE=1 for stage breakdown)"

    pso_s = f"PSO compiles {lc['pso_count']} (max {lc['pso_max_ms']:.1f}ms)"
    xrun_s = f"Audio xruns {lc['audio_xruns']} | Faults {lc['faults']}"

    pss_s = (
        f"PSS {pss_start:.1f}->{pss_end:.1f} MB ({pss_end - pss_start:+.1f})"
        if (pss_start is not None and pss_end is not None)
        else "PSS N/A"
    )
    t_s = (
        f"Temp {therm_start.get('TEMP', 0):.1f}->{therm_end.get('TEMP', 0):.1f}C | "
        f"PrimeCPU {therm_start.get('CPU7', 0):.0f}->{therm_end.get('CPU7', 0):.0f}MHz | "
        f"GPU {therm_start.get('GPU', 0):.0f}->{therm_end.get('GPU', 0):.0f}MHz"
    )

    return [
        f"[RP5-GATE] {pkg or 'unknown'} ({duration_s:.0f}s) | {pace_str}",
        f"[TIMESTATS] {sf_str}",
        f"[PIPELINE]  {pso_s} | {xrun_s}",
        f"[STAGE]     {split_str}",
        f"[MEM/THERM] {pss_s} | {t_s}",
    ]


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Black-box RP5 Benchmark Gate emitting a compact 5-line scorecard."
    )
    ap.add_argument("--serial", help="ADB device serial (auto-detected if omitted)")
    ap.add_argument("--package", help="Target Android package name (auto-detected from foreground if omitted)")
    ap.add_argument("--duration", type=int, default=30, help="Capture window in seconds (default: 30)")
    ap.add_argument("--soak", type=int, default=0, help="Thermal soak duration in seconds (overrides --duration, e.g. 300)")
    args = ap.parse_args()

    adb = find_adb()
    serial = args.serial or detect_serial(adb)
    pkg = args.package or detect_foreground_package(adb, serial) or ""
    window = args.soak if args.soak > 0 else args.duration

    # Clear telemetry counters before capture window and snapshot xboxrecomp.log offset
    run_adb(adb, serial, ["shell", "dumpsys SurfaceFlinger --timestats -clear -enable"])
    run_adb(adb, serial, ["logcat", "-c"])
    log_path = f"/sdcard/Android/data/{pkg}/files/xboxrecomp.log" if pkg else ""
    start_off = 0
    if log_path:
        sz_out = run_adb(adb, serial, ["shell", f"wc -c < {log_path} 2>/dev/null || echo 0"]).strip()
        start_off = int(sz_out) if sz_out.isdigit() else 0

    pss_start = read_pss_mb(adb, serial, pkg)
    therm_start = sample_sysfs(adb, serial)

    t0 = time.monotonic()
    while True:
        elapsed = time.monotonic() - t0
        remaining = window - elapsed
        if remaining <= 0:
            break
        time.sleep(min(remaining, 30.0))

    raw_sf = run_adb(adb, serial, ["shell", "dumpsys SurfaceFlinger --timestats -dump"])
    run_adb(adb, serial, ["shell", "dumpsys SurfaceFlinger --timestats -disable"])
    raw_log = run_adb(adb, serial, ["logcat", "-d", "-v", "brief"], timeout=20.0)
    if log_path:
        extra = run_adb(
            adb,
            serial,
            ["shell", f"tail -c +{start_off + 1} {log_path} 2>/dev/null || true"],
            timeout=20.0,
        )
        raw_log = raw_log + "\n" + extra
    pss_end = read_pss_mb(adb, serial, pkg)
    therm_end = sample_sysfs(adb, serial)

    sf_stats = parse_timestats(raw_sf)
    lc_stats = parse_logcat(raw_log)
    lines = format_scorecard(pkg, float(window), sf_stats, lc_stats, pss_start, pss_end, therm_start, therm_end)
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
