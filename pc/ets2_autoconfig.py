"""One-click ETS2 / ATS controls.sii wheel, pedal, and conflict cleanup configurator."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import re
import shutil
import subprocess


GAME_DIRS = ("Euro Truck Simulator 2", "American Truck Simulator")
PROFILE_SUBDIRS = ("profiles", "steam_profiles")

# ETS2 mix actions whose stale joy.* / derived(joy.*) controller bindings collide with auto-mapping or wheel steering.
CONFLICTING_MIX_PREFIXES = (
    "mix dsteerleft ",
    "mix dsteerright ",
    "mix dforward ",
    "mix dbackward ",
    "mix cstm_mod_1 ",
    "mix cstm_mod_2 ",
    "mix cstm_mod_3 ",
    "mix cstm_mod_4 ",
    "mix cstm_mod_5 ",
    "mix cstm_mod_6 ",
    "mix activate ",
    "mix menu ",
    "mix camreset ",
    "mix camzoom ",
    "mix navmap ",
    "mix photo_mode ",
    "mix advmouse ",
    "mix advzoomout ",
    "mix gear0 ",
    "mix gearsel1tgl ",
    "mix gear1 ",
    "mix gear2 ",
    "mix gear3 ",
    "mix gear4 ",
    "mix gear5 ",
    "mix gear6 ",
    "mix gear7 ",
    "mix gear8 ",
    "mix gear9 ",
    "mix gear10 ",
    "mix gear11 ",
    "mix gear12 ",
    "mix gear13 ",
    "mix gear14 ",
    "mix gear15 ",
    "mix gear16 ",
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


def _detect_vjoy_dinput_id() -> str | None:
    """Enumerates DirectInput8 devices on Windows to build ETS2's `di8.'{inst}|{prod}'` ID."""
    if os.name != "nt":
        return None
    try:
        class _GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", wintypes.DWORD),
                ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD),
                ("Data4", ctypes.c_ubyte * 8),
            ]

            def fmt(self) -> str:
                b = bytes(self.Data4)
                return (
                    f"{{{self.Data1:08X}-{self.Data2:04X}-{self.Data3:04X}-"
                    f"{b[0]:02X}{b[1]:02X}-{b[2]:02X}{b[3]:02X}{b[4]:02X}{b[5]:02X}{b[6]:02X}{b[7]:02X}}}"
                )

        class _DIDEVICEINSTANCEW(ctypes.Structure):
            _fields_ = [
                ("dwSize", wintypes.DWORD),
                ("guidInstance", _GUID),
                ("guidProduct", _GUID),
                ("dwDevType", wintypes.DWORD),
                ("tszInstanceName", ctypes.c_wchar * 260),
                ("tszProductName", ctypes.c_wchar * 260),
                ("guidFFDriver", _GUID),
                ("wUsagePage", wintypes.WORD),
                ("wUsage", wintypes.WORD),
            ]

        iid = _GUID(0xBF798031, 0x483A, 0x4DA2, (ctypes.c_ubyte * 8)(0xAA, 0x99, 0x5D, 0x64, 0xED, 0x36, 0x97, 0x00))
        k32 = ctypes.WinDLL("kernel32")
        k32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        k32.GetModuleHandleW.restype = wintypes.HMODULE
        di8 = ctypes.WinDLL("dinput8")
        di8.DirectInput8Create.argtypes = [
            wintypes.HINSTANCE,
            wintypes.DWORD,
            ctypes.POINTER(_GUID),
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_void_p,
        ]
        di8.DirectInput8Create.restype = ctypes.c_long

        hinst = k32.GetModuleHandleW(None)
        di_ptr = ctypes.c_void_p()
        if di8.DirectInput8Create(hinst, 0x0800, ctypes.byref(iid), ctypes.byref(di_ptr), None) != 0 or not di_ptr:
            return None

        vtable = ctypes.cast(ctypes.cast(di_ptr, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        enum_cb = ctypes.WINFUNCTYPE(wintypes.BOOL, ctypes.POINTER(_DIDEVICEINSTANCEW), wintypes.LPVOID)
        enum_devices = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.DWORD, enum_cb, wintypes.LPVOID, wintypes.DWORD)(vtable[4])
        release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtable[2])

        matches: list[str] = []

        @enum_cb
        def _on_dev(dev_ptr, _ctx) -> int:
            dev = dev_ptr.contents
            prod_guid = dev.guidProduct.fmt()
            name = f"{dev.tszProductName} {dev.tszInstanceName}".lower()
            if "vjoy" in name or prod_guid.startswith("{BEAD1234-"):
                matches.append(f"di8.'{dev.guidInstance.fmt()}|{prod_guid}'")
                return 0
            return 1

        try:
            enum_devices(di_ptr, 4, _on_dev, None, 1)  # DI8DEVCLASS_GAMECTRL = 4, DIEDFL_ATTACHEDONLY = 1
        finally:
            release(di_ptr)
        return matches[0] if matches else None
    except Exception:
        return None


def _detect_vjoy_id(root: Path) -> str | None:
    global_file = root / "global_controls.sii"
    if global_file.is_file():
        try:
            text = global_file.read_text(encoding="utf-8", errors="ignore")
            # e.g. display_names[7]: "`di8.'{...}|{BEAD1234-...}'`|vJoy Device"
            for line in text.splitlines():
                if "vjoy" in line.lower() and "`" in line:
                    match = re.search(r"`([^`]+)`\s*\|", line)
                    if match:
                        return match.group(1)
        except OSError:
            pass
    return _detect_vjoy_dinput_id()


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
    tick_match = re.match(r'^(mix\s+\S+\s+`)(.*)(`)$', inner)
    if not tick_match:
        return line
    mhead, expr, mtail = tick_match.groups()
    if "joy." not in expr and "ui_joy." not in expr and "cstm_mod_" not in expr:
        return line
    parts = [p.strip() for p in re.split(r'\s*\|\|\s*|\s*\|\s*', expr)]
    kept = [p for p in parts if p and "joy." not in p and "ui_joy." not in p and "cstm_mod_" not in p]
    cleaned = " | ".join(kept)
    return f"{prefix}{mhead}{cleaned}{mtail}{suffix}"


def _parse_controls_fields(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for raw_line in text.splitlines():
        match = re.match(r'^\s*config_lines\[\d+\]:\s*"([^"]+)"', raw_line)
        if not match:
            continue
        inner = match.group(1)
        if inner.startswith("constant "):
            parts = inner.split(None, 2)
            if len(parts) == 3:
                fields[f"constant {parts[1]}"] = parts[2]
        elif "`" in inner:
            tick = re.match(r'^(.+?)\s+`(.*)`$', inner)
            if tick:
                fields[tick.group(1)] = tick.group(2)
    return fields


def inspect_profiles(
    preferred_driver: str = "auto",
    active_driver: str = "",
    vjoy_available: bool = True,
    xinput_available: bool = True,
) -> dict:
    """Checks ETS2/ATS controls.sii profiles and returns wheel-readiness diagnostics."""
    roots = find_game_roots()
    if not roots:
        return {
            "status": "no_game",
            "ok": False,
            "summary": "ETS2 / ATS Documents folder not found yet.",
            "issues": ["no game folder"],
            "profiles": [],
        }

    expected_backend = active_driver or (
        "xinput" if (preferred_driver == "xinput" or (preferred_driver == "auto" and not vjoy_available and xinput_available))
        else ("vjoy" if (vjoy_available or preferred_driver == "vjoy") else "")
    )

    profiles_info: list[dict] = []
    all_issues: list[str] = []
    for root in roots:
        for sub in PROFILE_SUBDIRS:
            sub_dir = root / sub
            if not sub_dir.is_dir():
                continue
            for prof in sub_dir.iterdir():
                if not prof.is_dir():
                    continue
                cfg = prof / "controls.sii"
                if not cfg.is_file():
                    continue
                try:
                    fields = _parse_controls_fields(cfg.read_text(encoding="utf-8", errors="ignore"))
                except OSError:
                    continue

                dev = fields.get("device joy", "")
                steer_in = fields.get("input j_steer", "")
                relat = fields.get("constant c_relatsteer", "")
                dleft = fields.get("mix dsteerleft", "")
                dright = fields.get("mix dsteerright", "")
                steer_c = fields.get("mix j_steer_c", "1")

                if "xinput" in dev.lower():
                    cfg_backend = "xinput"
                elif dev:
                    cfg_backend = "vjoy"
                else:
                    cfg_backend = ""

                issues: list[str] = []
                if not dev:
                    issues.append("device joy is unbound")
                if steer_in != "joy.x":
                    issues.append(f"j_steer is {steer_in or 'unbound'}")
                if steer_c.strip() != "1":
                    issues.append("j_steer_c calibration disabled")
                try:
                    if relat and float(relat) >= 0.5:
                        issues.append("relative gamepad steering is ON (c_relatsteer=1)")
                except ValueError:
                    pass
                if "joy." in dleft or "joy." in dright:
                    issues.append("stale derived(joy.*) steer mix")
                if expected_backend and cfg_backend and cfg_backend != expected_backend:
                    issues.append(f"ETS2 expects {cfg_backend.upper()} while PC is {expected_backend.upper()}")

                profiles_info.append({
                    "profile": f"{root.name}/{prof.name}",
                    "backend": cfg_backend,
                    "issues": issues,
                })
                for iss in issues:
                    if iss not in all_issues:
                        all_issues.append(iss)

    if not profiles_info:
        return {
            "status": "no_profiles",
            "ok": False,
            "summary": "ETS2 folder found, but no profile controls.sii exists yet. Launch ETS2 once.",
            "issues": ["no profiles"],
            "profiles": [],
        }

    if not all_issues:
        backends = sorted({p["backend"].upper() for p in profiles_info if p["backend"]})
        label = "/".join(backends) or "WHEEL"
        return {
            "status": "ready",
            "ok": True,
            "summary": f"ETS2 wheel ready ({label} · absolute steering active).",
            "issues": [],
            "profiles": profiles_info,
        }

    return {
        "status": "needs_setup",
        "ok": False,
        "summary": "ETS2 wheel needs 1-Click Setup: " + "; ".join(all_issues[:2]),
        "issues": all_issues,
        "profiles": profiles_info,
    }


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
            "mix j_steer_c": "1",
            "mix j_throttle_c": "1",
            "mix j_brake_c": "1",
            "mix j_clutch_c": "1",
        }
        const_map = {
            "c_jisteer": "0.000000",
            "c_relatsteer": "0.000000",
            "c_rsteersens": "1.000000",
            "c_steer_func": "0.000000",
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
            "mix j_steer_c": "1",
            "mix j_throttle_c": "1",
            "mix j_brake_c": "1",
            "mix j_clutch_c": "1",
        }
        const_map = {
            "c_jisteer": "0.000000",
            "c_relatsteer": "0.000000",
            "c_rsteersens": "1.000000",
            "c_steer_func": "0.000000",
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
    used_backends: set[str] = set()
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
                    used_backends.add(backend_for_root.upper())
                    configured.append(f"{root.name}/{prof.name} ({backend_for_root})")

    if not configured:
        if missing_vjoy_guid:
            return {
                "ok": False,
                "error": "Could not detect vJoy DirectInput GUID. Check vJoy is enabled, then click 1-Click Setup again.",
            }
        return {
            "ok": False,
            "error": "Found game folder, but no profile controls.sii files exist yet. Load your driver profile once inside ETS2/ATS.",
        }

    backend_label = "/".join(sorted(used_backends)) or target_backend.upper()
    return {
        "ok": True,
        "count": len(configured),
        "profiles": configured,
        "message": f"Configured {len(configured)} profile(s) ({backend_label}) with absolute wheel steering + clean controls.sii.",
    }
