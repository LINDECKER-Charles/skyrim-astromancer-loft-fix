#!/usr/bin/env python3
"""Render the views of shots.json before and after the patch: the same place, the same cameras, two load orders.

Usage (from anywhere). Paths are arguments or environment variables:
    --data / SKYRIM_DATA          the game's Data folder
    --jks / JKS_SKYRIM            JKs Skyrim.esp in its mod folder, or that folder
    --loft / ASTRONOMERS_LOFT     loftattic.esp in its mod folder, or that folder
    BLENDER                       blender.exe (5.1)
    PYNIFLY                       folder that holds PyNifly's io_scene_nifly

    python -I tools/visuals/scenes.py --draft
    python -I tools/visuals/scenes.py --only street --skip-export --skip-build --draft

SceneExport exports each scene (read-only) into work/scenes/<scene>/, scene3d.py assembles it in Blender
(work/scenes/<scene>.blend), then renders the shots into work/scenes/frames/<scene>/ (drafts/ with --draft).
"after" adds the patch built under dist/ and is skipped while there is none. Everything runs one step at a time, at
below-normal priority.
"""
import argparse
import ctypes
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / "work" / "scenes"
EXPORTER = HERE / "SceneExport"
EXPORTER_DLL = EXPORTER / "bin" / "Release" / "net10.0" / "SceneExport.dll"
MASTERS = ("Skyrim.esm", "Update.esm", "Dawnguard.esm", "HearthFires.esm", "Dragonborn.esm")
PRIORITY = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
MEMORY_NEEDED = 4 * 1024 ** 3  # physical, free before Blender starts
COMMIT_NEEDED = 15 * 1024 ** 3  # virtual: a game left running can use most of it, and would be the one to crash
MEMORY_WAIT = 300  # seconds
SMALL_RADIUS = 1100


def run(what, cmd):
    start = time.monotonic()
    result = subprocess.run(list(map(str, cmd)), cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                            errors="replace", creationflags=PRIORITY)
    if result.returncode:
        sys.exit(f"{what} failed (exit {result.returncode})\n{result.stdout[-3000:]}\n{result.stderr[-3000:]}")
    print(f"{what}: {time.monotonic() - start:.0f} s", flush=True)
    return result.stdout


def free_memory():
    """Free physical and virtual memory, in bytes."""
    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong) for name in
            ("total", "available", "totalPage", "availablePage", "totalVirtual", "availableVirtual", "extended")]

    status = Status(length=ctypes.sizeof(Status))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return status.available, status.availablePage


def enough_memory():
    """Wait for the free memory Blender needs; False if it never comes."""
    deadline = time.monotonic() + MEMORY_WAIT
    while any(free < needed for free, needed in zip(free_memory(), (MEMORY_NEEDED, COMMIT_NEEDED))):
        if time.monotonic() > deadline:
            return False
        time.sleep(15)
    return True


def outdated(export, patch):
    """True when the patch was rebuilt since the scene was exported."""
    return not export.is_file() or export.stat().st_mtime < patch.stat().st_mtime


class Setup:
    def __init__(self, args):
        self.args = args

    @staticmethod
    def path(value, variable, what):
        value = value or os.environ.get(variable) or sys.exit(f"set {variable} (or its option) to {what}")
        path = Path(value)
        return path if path.exists() else sys.exit(f"{variable}: not found: {path}")

    def folder(self, value, variable, what):
        """Mod folder of a plugin: the meshes and textures are read next to it."""
        path = self.path(value, variable, what)
        return path.parent if path.is_file() else path

    def plugin(self, folder, name):
        file = folder / name
        return file if file.is_file() else sys.exit(f"no {name} in {folder}")

    def patch(self):
        found = sorted(p for p in (ROOT / "dist").rglob("*") if p.suffix.lower() in (".esp", ".esm", ".esl"))
        if len(found) > 1:
            sys.exit(f"several plugins under dist/: {', '.join(p.name for p in found)}")
        return found[0] if found else None

    def export(self, scene, patch, settings, radius):
        data = self.path(self.args.data, "SKYRIM_DATA", "the game's Data folder")
        jks = self.folder(self.args.jks, "JKS_SKYRIM", "JKs Skyrim.esp, in its mod folder")
        loft = self.folder(self.args.loft, "ASTRONOMERS_LOFT", "loftattic.esp, in its mod folder")
        plugins = [self.plugin(data, m) for m in MASTERS]
        plugins += [self.plugin(jks, "JKs Skyrim.esp"), self.plugin(loft, "loftattic.esp")]
        assets = [loft, jks]  # later in the load order wins
        if patch:
            plugins.append(patch)
            assets.insert(0, patch.parent)
        out = run(f"export {scene}", [
            "dotnet", EXPORTER_DLL, "--data", data, "--plugins", ";".join(map(str, plugins)),
            "--assets", ";".join(map(str, assets)), "--worldspace", settings["worldspace"],
            "--centre", ",".join(map(str, settings["centre"])), "--radius", radius, "--out", WORK / scene])
        print(out.strip())

    def blender(self, what, *args):
        program = self.path(None, "BLENDER", "the path of blender.exe")
        self.path(None, "PYNIFLY", "the folder that holds io_scene_nifly")
        if not enough_memory():
            sys.exit(f"not enough free memory for Blender: {what} not started, retry later")
        out = run(what, [program, "-b", "--factory-startup", "-t", self.args.threads, "--python-exit-code", "3",
                         "--python", HERE / "scene3d.py", "--", *args])
        print("\n".join(l for l in out.splitlines() if l.startswith(("built", "  unread", "rendered"))), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", help="Skyrim Data folder (SKYRIM_DATA)")
    ap.add_argument("--jks", help="JKs Skyrim.esp or its mod folder (JKS_SKYRIM)")
    ap.add_argument("--loft", help="loftattic.esp or its mod folder (ASTRONOMERS_LOFT)")
    ap.add_argument("--only", help="comma-separated shot names")
    ap.add_argument("--scene", choices=("before", "after"), help="one load order only (default: both)")
    ap.add_argument("--skip-export", action="store_true", help="reuse the exported scenes")
    ap.add_argument("--skip-build", action="store_true", help="reuse the assembled scenes too")
    ap.add_argument("--draft", action="store_true", help="768x432, few samples, into work/scenes/drafts/")
    ap.add_argument("--device", choices=("cpu", "gpu"), default="cpu")
    ap.add_argument("--threads", type=int, default=6, help="Blender threads (default: 6)")
    args = ap.parse_args()
    args.threads = max(1, min(args.threads, (os.cpu_count() or 2) // 2))
    setup = Setup(args)

    config = json.loads((HERE / "shots.json").read_text(encoding="utf-8"))
    names = [s["name"] for s in config["shots"]]
    wanted = set(args.only.split(",")) if args.only else set(names)
    if wanted - set(names):
        sys.exit(f"no shot {sorted(wanted - set(names))} (shots: {', '.join(names)})")

    scenes = {"before": None}
    if patch := setup.patch():
        scenes["after"] = patch
    else:
        print("no patch under dist/: scene 'after' skipped")
    if args.scene:
        scenes = {name: plugin for name, plugin in scenes.items() if name == args.scene}

    if not (args.skip_export or args.skip_build):
        run("dotnet build", ["dotnet", "build", EXPORTER, "-c", "Release", "--nologo", "-v", "q"])
        settings = config["export"]
        # one radius for both scenes, so that they stay comparable
        radius = settings["radius"] if enough_memory() else min(settings["radius"], SMALL_RADIUS)
        for scene, plugin in scenes.items():
            setup.export(scene, plugin, settings, radius)
    elif "after" in scenes and not args.skip_build and outdated(WORK / "after" / "scene.json", scenes["after"]):
        setup.export("after", scenes["after"], config["export"], config["export"]["radius"])
    if not args.skip_build:
        for scene in scenes:
            setup.blender(f"build {scene}", "build", WORK / scene, WORK / f"{scene}.blend")

    elif "after" in scenes and outdated(WORK / "after.blend", scenes["after"]):
        print("warning: the patch is newer than the assembled 'after' scene: run without --skip-build")

    listing = WORK / "shots.selected.json"
    WORK.mkdir(parents=True, exist_ok=True)
    for scene in scenes:
        shots = [{**s, "sky": {**config.get("sky", {}), **s.get("sky", {})}} for s in config["shots"]
                 if s["name"] in wanted and scene in s.get("scenes", scenes)]
        if not shots:
            continue
        listing.write_text(json.dumps(shots), encoding="utf-8")
        frames = WORK / ("drafts" if args.draft else "frames") / scene
        setup.blender(f"render {scene}", "shoot", WORK / scene, WORK / f"{scene}.blend", listing, frames,
                      "--device", args.device, "--threads", args.threads, *(["--draft"] if args.draft else []))


if __name__ == "__main__":
    main()
