"""ffprobe/ffmpeg for the HLS pipeline (research R4).

Pure parts (probe parsing, ladder choice, command builders, thumbnail VTT) are unit-tested; `run`
executes a command and reports progress from `-progress pipe:1`.
"""

from __future__ import annotations

import json
import math
import subprocess
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

THUMB_WIDTH = 160
SPRITE_COLUMNS = SPRITE_ROWS = 10
SEGMENT_SECONDS = 4

# (shorter side, video bitrate in kb/s); never above the source (FR-007, clarification Q2)
LADDER = ((360, 800), (480, 1400), (720, 2800), (1080, 5000))


class ProbeError(Exception):
    """The file is not a playable video (shown to editors as the failure reason)."""


@dataclass(frozen=True)
class Probe:
    duration: float
    width: int  # display size, after rotation
    height: int
    has_audio: bool

    @property
    def shorter(self) -> int:
        return min(self.width, self.height)

    @property
    def portrait(self) -> bool:
        return self.height > self.width


@dataclass(frozen=True)
class Rung:
    height: int  # shorter side ("720p")
    kbps: int


def parse_probe(data: dict[str, Any]) -> Probe:
    streams = data.get("streams") or []
    video = next(
        (s for s in streams if s.get("codec_type") == "video"
         and not (s.get("disposition") or {}).get("attached_pic")),
        None,
    )  # fmt: skip
    if video is None:
        raise ProbeError("This file has no video stream.")
    try:
        duration = float((data.get("format") or {}).get("duration") or video.get("duration"))
        width, height = int(video["width"]), int(video["height"])
    except (TypeError, ValueError, KeyError) as exc:
        raise ProbeError("The video could not be read (unknown length or size).") from exc
    if duration <= 0 or width <= 0 or height <= 0:
        raise ProbeError("The video could not be read (unknown length or size).")
    rotation = abs(int(float((video.get("tags") or {}).get("rotate", 0) or 0)))
    for side in video.get("side_data_list") or []:
        if "rotation" in side:
            rotation = abs(int(float(side["rotation"])))
    if rotation % 180 == 90:
        width, height = height, width
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    return Probe(duration=duration, width=width, height=height, has_audio=has_audio)


def probe(path: Path) -> Probe:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams",
         str(path)],
        capture_output=True, text=True, timeout=120, check=False,
    )  # fmt: skip
    if result.returncode != 0:
        raise ProbeError("This file is not a video that can be processed.")
    try:
        return parse_probe(json.loads(result.stdout or "{}"))
    except json.JSONDecodeError as exc:
        raise ProbeError("This file is not a video that can be processed.") from exc


def ladder(info: Probe) -> list[Rung]:
    rungs = [Rung(h, kbps) for h, kbps in LADDER if h <= info.shorter]
    if not rungs:  # tiny source: one rung at its own size
        rungs = [Rung(info.shorter - info.shorter % 2, LADDER[0][1])]
    return rungs


def _scale(rung: Rung, info: Probe) -> str:
    return f"scale=w={rung.height}:h=-2" if info.portrait else f"scale=w=-2:h={rung.height}"


def hls_command(
    source: Path, out: Path, rungs: list[Rung], info: Probe, *, threads: int
) -> list[str]:
    """One decode → split → x264 per rung → fMP4 HLS with a master playlist (research R4)."""
    count = len(rungs)
    split = f"[0:v]split={count}" + "".join(f"[s{i}]" for i in range(count))
    scales = ";".join(f"[s{i}]{_scale(r, info)}[v{i}]" for i, r in enumerate(rungs))
    cmd = ["ffmpeg", "-v", "error", "-y", "-nostats", "-progress", "pipe:1",
           "-threads", str(threads), "-i", str(source),
           "-filter_complex", f"{split};{scales}"]  # fmt: skip
    for i, rung in enumerate(rungs):
        cmd += ["-map", f"[v{i}]", f"-c:v:{i}", "libx264", f"-profile:v:{i}", "high",
                f"-crf:v:{i}", "21", f"-maxrate:v:{i}", f"{rung.kbps}k",
                f"-bufsize:v:{i}", f"{rung.kbps * 2}k"]  # fmt: skip
        if info.has_audio:
            cmd += ["-map", "0:a:0", f"-c:a:{i}", "aac", f"-b:a:{i}", "128k", f"-ac:a:{i}", "2"]
    stream_map = " ".join(
        f"v:{i},a:{i},name:{r.height}" if info.has_audio else f"v:{i},name:{r.height}"
        for i, r in enumerate(rungs)
    )
    cmd += [
        "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-force_key_frames", "expr:gte(t,n_forced*2)", "-sc_threshold", "0",
        "-f", "hls", "-hls_time", str(SEGMENT_SECONDS), "-hls_playlist_type", "vod",
        "-hls_segment_type", "fmp4", "-hls_flags", "independent_segments",
        "-hls_fmp4_init_filename", "init.mp4",
        "-hls_segment_filename", (out / "%v" / "seg_%04d.m4s").as_posix(),
        "-master_pl_name", "master.m3u8", "-var_stream_map", stream_map,
        (out / "%v" / "index.m3u8").as_posix(),  # "/" also in the master playlist (Windows)
    ]  # fmt: skip
    return cmd


def poster_command(source: Path, target: Path, info: Probe) -> list[str]:
    at = min(info.duration * 0.1, 60.0)
    return ["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", str(source),
            "-vf", "thumbnail=25,scale=w='min(1920,iw)':h=-2", "-frames:v", "1", "-q:v", "3",
            str(target)]  # fmt: skip


def thumb_interval(duration: float) -> float:
    return max(5.0, duration / 200)


def thumb_height(info: Probe) -> int:
    return max(2, round(THUMB_WIDTH * info.height / info.width / 2) * 2)


def sprite_command(source: Path, out: Path, info: Probe) -> list[str]:
    interval = thumb_interval(info.duration)
    return ["ffmpeg", "-v", "error", "-y", "-i", str(source),
            "-vf", f"fps=1/{interval:g},scale={THUMB_WIDTH}:{thumb_height(info)},"
                   f"tile={SPRITE_COLUMNS}x{SPRITE_ROWS}",
            "-q:v", "5", (out / "thumbs_%03d.jpg").as_posix()]  # fmt: skip


def _vtt_time(seconds: float) -> str:
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{int(hours):02d}:{int(minutes):02d}:{secs:06.3f}"


def thumbnails_vtt(info: Probe) -> str:
    """WebVTT pointing every interval at a tile of the sprite sheets (`#xywh=`)."""
    interval = thumb_interval(info.duration)
    frames = max(1, math.ceil(info.duration / interval))
    per_sheet = SPRITE_COLUMNS * SPRITE_ROWS
    height = thumb_height(info)
    lines = ["WEBVTT", ""]
    for index in range(frames):
        sheet, cell = divmod(index, per_sheet)
        row, column = divmod(cell, SPRITE_COLUMNS)
        start, end = index * interval, min((index + 1) * interval, info.duration)
        lines += [
            f"{_vtt_time(start)} --> {_vtt_time(end)}",
            f"thumbs_{sheet + 1:03d}.jpg#xywh={column * THUMB_WIDTH},{row * height},"
            f"{THUMB_WIDTH},{height}",
            "",
        ]
    return "\n".join(lines)


def _progress_lines(process: subprocess.Popen[str]) -> Iterator[str]:
    if process.stdout is not None:
        yield from process.stdout


def run(cmd: list[str], *, duration: float = 0, on_progress: Callable[[float], None] | None = None,
        cwd: Path | None = None, timeout_factor: float = 6.0) -> None:  # fmt: skip
    """Run ffmpeg; call `on_progress(fraction)` from its progress output. Raises on failure.

    `cwd`: the HLS muxer also writes fMP4 init segments relative to the working directory.
    """
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                          cwd=cwd) as proc:  # fmt: skip
        for line in _progress_lines(proc):
            if on_progress and duration and line.startswith("out_time_us="):
                try:
                    done = int(line.split("=", 1)[1]) / 1_000_000
                except ValueError:
                    continue
                on_progress(max(0.0, min(1.0, done / duration)))
        stderr = proc.stderr.read() if proc.stderr else ""
        code = proc.wait(timeout=max(600.0, duration * timeout_factor))
    if code != 0:
        raise RuntimeError(
            stderr.strip().splitlines()[-1] if stderr.strip() else f"ffmpeg exit {code}"
        )
