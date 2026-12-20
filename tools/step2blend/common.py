"""Shared helpers for step2blend. Stdlib only — imported by every stage (Blender's python, system python)."""
from __future__ import annotations

import hashlib
import json
import os
import resource
import sys
import time
from dataclasses import dataclass
from pathlib import Path

TOOL_VERSION = "0.1.0"
AUX_DIR_SUFFIX = ".step2blend"
STEP_EXTS = (".stp", ".step")

_T0 = time.time()


def rss_mb() -> float:
    v = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return v / (1024 * 1024) if sys.platform == "darwin" else v / 1024


def log(msg: str, phase: str | None = None) -> None:
    t = time.strftime("%H:%M:%S")
    p = f" [{phase}]" if phase else ""
    print(f"[{t} +{time.time() - _T0:7.1f}s rss={rss_mb():6.0f}MB]{p} {msg}", flush=True)


def sha256_file(path: Path | str, chunk: int = 8 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def is_step_file(path: Path | str) -> bool:
    p = Path(path)
    if p.suffix.lower() not in STEP_EXTS or p.name.endswith(".tmp"):
        return False
    return not any(part.endswith(AUX_DIR_SUFFIX) for part in p.parts)


@dataclass(frozen=True)
class OutputPaths:
    step: Path

    @property
    def stem(self) -> str:
        return self.step.stem

    @property
    def dir(self) -> Path:
        return self.step.parent

    @property
    def blend(self) -> Path:
        return self.dir / f"{self.stem}.blend"

    @property
    def glb(self) -> Path:
        return self.dir / f"{self.stem}.glb"

    @property
    def aux_dir(self) -> Path:
        return self.dir / f"{self.stem}{AUX_DIR_SUFFIX}"

    @property
    def raw_glb(self) -> Path:
        return self.aux_dir / "raw.glb"

    @property
    def assembly_json(self) -> Path:
        return self.aux_dir / "assembly.json"

    @property
    def stats_json(self) -> Path:
        return self.aux_dir / "stats.json"

    @property
    def checks_json(self) -> Path:
        return self.aux_dir / "checks.json"

    @property
    def parts_csv(self) -> Path:
        return self.aux_dir / "parts.csv"

    @property
    def preview_png(self) -> Path:
        return self.aux_dir / "preview.png"

    @property
    def log(self) -> Path:
        return self.aux_dir / "log.txt"

    @property
    def manifest(self) -> Path:
        return self.aux_dir / "manifest.json"

    @staticmethod
    def tmp(path: Path) -> Path:
        # Blender's save_as_mainfile insists on a .blend extension, so keep it last.
        if path.suffix == ".blend":
            return path.with_name(f"{path.stem}.tmp.blend")
        return path.with_name(path.name + ".tmp")


def load_json(path: Path | str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def dump_json(obj, path: Path | str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = OutputPaths.tmp(path)
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
    os.replace(tmp, path)


def safe_name(s: str, maxlen: int = 63) -> str:
    """Clamp to Blender's 63-byte name limit, keeping the tail (the '#n' suffix) and a hash of the middle."""
    s = s or "unnamed"
    if len(s.encode("utf-8")) <= maxlen:
        return s
    h = hashlib.sha1(s.encode("utf-8")).hexdigest()[:6]
    tail = s[-12:]
    head = s
    while len((head + "~" + h + tail).encode("utf-8")) > maxlen:
        head = head[:-1]
    return head + "~" + h + tail


def assign_object_names(nodes: list[dict]) -> None:
    """Deterministic unique Blender object names: PN, PN#2, PN#3 ... in DFS order (nodes already ordered)."""
    seen: dict[str, int] = {}
    for n in nodes:
        pn = n.get("part_number") or "unnamed"
        k = seen.get(pn, 0) + 1
        seen[pn] = k
        n["instance_index"] = k
        n["object_name"] = safe_name(pn if k == 1 else f"{pn}#{k}")
