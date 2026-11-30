"""One-click ETS2 / ATS controls.sii wheel, pedal, and conflict cleanup configurator."""

from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess


GAME_DIRS = ("Euro Truck Simulator 2", "American Truck Simulator")
PROFILE_SUBDIRS = ("profiles", "steam_profiles")

# ETS2 truck mix actions whose stale joy.* controller bindings can collide if left around.
CONFLICTING_MIX_PREFIXES = (
    "mix attach ",
    "mix rblinker ",
    "mix lblinker ",
    "mix hblight ",
    "mix geardown ",
    "mix gearup ",
    "mix retarderdown ",
    "mix retarderup ",
    "mix beacon ",
    "mix horn ",
    "mix airhorn ",
    "mix light ",
    "mix wipers ",
    "mix engine ",
    "mix flasher4way ",
    "mix cruiectrl ",
    "mix parkingbrake ",
    "mix camcycle ",
    "mix cam1 ",
    "mix lookleft ",
    "mix lookright ",
)


def find_game_roots() -> list[Path]:
    candidates: list[Path] = []
    seen: set[Path] = set()
    user_profile = os.environ.get("USERPROFILE")
    onedrive = os.environ.get("OneDrive") or os.environ.get("OneDriveConsumer") or os.environ.get("OneDriveCommercial")
    doc_dirs = []
    if user_profile:
        doc_dirs.append(Path(user_profile) / "Documents")
    if onedrive:
        doc_dirs.append(Path(onedrive) / "Documents")
    doc_dirs.append(Path.home() / "Documents")

    for doc_dir in doc_dirs:
        for game in GAME_DIRS:
            root = doc_dir / game
            try:
                resolved = root.resolve()
            except OSError:
                resolved = root
            if root.is_dir() and resolved not in seen:
                seen.add(resolved)
                candidates.append(root)
    return candidates


def is_truck_sim_running() -> str | None:
    if os.name != "nt":
        return None
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        out = subprocess.check_output(
            ["tasklist", "/FO", "CSV", "/NH"],
            text=True,
            creationflags=flags,
            stderr=subprocess.DEVNULL,
            timeout=3.0,
        )
    except Exception:
        return None
    low = out.lower()
    if "eurotrucks2.exe" in low:
        return "Euro Truck Simulator 2"
    if "amtrucks.exe" in low:
        return "American Truck Simulator"
    return None


def _detect_vjoy_id(root: Path) -> str | None:
    global_file = root / "global_controls.sii"
    if not global_file.is_file():
        return None
    try:
        text = global_file.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    # e.g. display_names[7]: "`di8.'{...}|{BEAD1234-...}'`|vJoy Device"
    for line in text.splitlines():
        if "vjoy" in line.lower() and "`" in line:
            match = re.search(r"`([^`]+)`\s*\|", line)
            if match:
                return match.group(1)
    return None


def _replace_config_value(line: str, key: str, new_val: str, is_constant: bool = False) -> str | None:
    match = re.match(r'^(\s*config_lines\[\d+\]:\s*")([^"]+)(".*)$', line)
    if not match:
        return None
    prefix, inner, suffix = match.groups()
    if is_constant:
        if inner.startswith(f"constant {key} "):
            return f"{prefix}constant {key} {new_val}{suffix}"
        return None
    if inner.startswith(f"{key} `"):
        return f"{prefix}{key} `{new_val}`{suffix}"
    return None


def _strip_joy_from_mix(line: str) -> str:
    match = re.match(r'^(\s*config_lines\[\d+\]:\s*")([^"]+)(".*)$', line)
    if not match:
        return line
    prefix, inner, suffix = match.groups()
    if not inner.startswith(CONFLICTING_MIX_PREFIXES):
        return line
    # Remove any `|| ...` or `| joy...` branches inside the backticked mix formula while keeping `keyboard.*` & `semantical.*`
    tick_match = re.match(r'^(mix\s+\S+\s+`)(.*)(`)$', inner)
    if not tick_match:
        return line
    mhead, expr, mtail = tick_match.groups()
    if "joy." not in expr and "ui_joy." not in expr:
        return line
    parts = [p.strip() for p in re.split(r'\s*\|\|\s*|\s*\|\s*', expr)]
    kept = [p for p in parts if p and "joy." not in p and "ui_joy." not in p and "cstm_mod_" not in p]
    if not kept:
        return line
    cleaned = " | ".join(kept)
    return f"{prefix}{mhead}{cleaned}{mtail}{suffix}"


def patch_controls_file(controls_path: Path, backend: str, device_id: str) -> bool:
    """Patches one ETS2/ATS controls.sii cleanly after creating a backup copy."""
    original = controls_path.read_text(encoding="utf-8", errors="ignore")
    backup = controls_path.with_name(controls_path.name + ".pocketcontroller.bak")
    if not backup.exists():
        shutil.copy2(controls_path, backup)

    if backend == "xinput":
        axis_map = {
            "device joy": device_id,
            "input j_steer": "joy.x",
            "input j_throttle": "joy.rt",
            "input j_brake": "joy.lt",
            "input j_clutch": "joy.ry",
        }
        const_map = {
            "c_jisteer": "0.000000",
            "c_jzthrottle": "1.000000",
            "c_jithrottle": "0.000000",
            "c_jzbrake": "1.000000",
            "c_jibrake": "0.000000",
            "c_jzclutch": "1.000000",
            "c_jiclutch": "1.000000",
            "c_steer_dz": "0.000000",
            "c_throt_dz": "0.020000",
            "c_brake_dz": "0.020000",
            "c_clutch_dz": "0.030000",
        }
    else:
        axis_map = {
            "device joy": device_id,
            "input j_steer": "joy.x",
            "input j_throttle": "joy.y",
            "input j_brake": "joy.z",
            "input j_clutch": "joy.rx",
        }
        const_map = {
            "c_jisteer": "0.000000",
            "c_jzthrottle": "0.000000",
            "c_jithrottle": "0.000000",
            "c_jzbrake": "0.000000",
            "c_jibrake": "0.000000",
            "c_jzclutch": "0.000000",
            "c_jiclutch": "0.000000",
            "c_steer_dz": "0.000000",
            "c_throt_dz": "0.020000",
            "c_brake_dz": "0.020000",
            "c_clutch_dz": "0.030000",
        }

    eol = "\r\n" if "\r\n" in original else "\n"
    out_lines: list[str] = []
    for raw_line in original.splitlines():
        updated = raw_line
        replaced = False
        for k, v in axis_map.items():
            res = _replace_config_value(updated, k, v, is_constant=False)
            if res is not None:
                updated = res
                replaced = True
                break
        if not replaced:
            for k, v in const_map.items():
                res = _replace_config_value(updated, k, v, is_constant=True)
                if res is not None:
                    updated = res
                    replaced = True
                    break
        if not replaced:
            updated = _strip_joy_from_mix(updated)
        out_lines.append(updated)

    new_text = eol.join(out_lines) + eol
    if new_text != original:
        controls_path.write_text(new_text, encoding="utf-8")
        return True
    return False


def configure_profiles(preferred_driver: str = "auto", vjoy_available: bool = True, xinput_available: bool = True) -> dict:
    """Auto-configures ETS2/ATS controls.sii profiles for zero-hassle wheel & pedal input."""
    running = is_truck_sim_running()
    if running:
        return {
            "ok": False,
            "error": f"Close {running} first so it does not overwrite controls.sii on exit.",
        }

    roots = find_game_roots()
    if not roots:
        return {
            "ok": False,
            "error": "No Euro Truck Simulator 2 or American Truck Simulator Documents folder was found.",
        }

    if preferred_driver == "xinput" or (preferred_driver == "auto" and not vjoy_available and xinput_available):
        target_backend = "xinput"
    elif vjoy_available or preferred_driver == "vjoy":
        target_backend = "vjoy"
    else:
        return {
            "ok": False,
            "error": "Neither vJoy nor ViGEmBus (Xbox 360) driver is available on this PC.",
        }

    configured: list[str] = []
    missing_vjoy_guid = False
    for root in roots:
        if target_backend == "vjoy":
            dev_id = _detect_vjoy_id(root)
            if not dev_id:
                if xinput_available and preferred_driver == "auto":
                    backend_for_root = "xinput"
                    dev_id = "xinput.xinput_gamepad_1"
                else:
                    missing_vjoy_guid = True
                    continue
            else:
                backend_for_root = "vjoy"
        else:
            backend_for_root = "xinput"
            dev_id = "xinput.xinput_gamepad_1"

        for sub in PROFILE_SUBDIRS:
            sub_dir = root / sub
            if not sub_dir.is_dir():
                continue
            for prof in sub_dir.iterdir():
                if not prof.is_dir():
                    continue
                cfg = prof / "controls.sii"
                if cfg.is_file():
                    patch_controls_file(cfg, backend_for_root, dev_id)
                    configured.append(f"{root.name}/{prof.name} ({backend_for_root})")

    if not configured:
        if missing_vjoy_guid:
            return {
                "ok": False,
                "error": "ETS2 has not detected vJoy Device in global_controls.sii yet. Launch ETS2 once with Pocket Controller running, close ETS2, then click Auto-Setup again.",
            }
        return {
            "ok": False,
            "error": "Found game folder, but no profile controls.sii files exist yet. Load your driver profile once inside ETS2/ATS.",
        }

    return {
        "ok": True,
        "count": len(configured),
        "profiles": configured,
        "message": f"Configured {len(configured)} profile(s) ({target_backend.upper()}) with wheel/pedals + saved backup.",
    }
