"""Windows hardware-scancode keyboard synthesis for zero-setup Euro Truck mode."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
from typing import Callable, Iterable


INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
MAPVK_VK_TO_VSC_EX = 4

# Euro Truck Simulator 2 / American Truck Simulator default keyboard shortcuts.
# Indices 0..15 match ControllerPad / ControllerPadView Euro Truck button slots.
EUROTRUCK_BUTTON_VKS: dict[int, int] = {
    0: 0x54,   # TRAILER -> T (attach)
    1: 0xDD,   # BLINK R -> ] (rblinker)
    2: 0xDB,   # BLINK L -> [ (lblinker)
    3: 0x4B,   # HI-BEAM -> K (hblight)
    4: 0xA2,   # SHFT -  -> Left Ctrl (geardown)
    5: 0xA0,   # SHFT +  -> Left Shift (gearup)
    6: 0xBA,   # RET -   -> ; (retarderdown)
    7: 0xDE,   # RET +   -> ' (retarderup)
    8: 0x4F,   # BEACON  -> O (beacon)
    9: 0x48,   # HORN    -> H (horn)
    10: 0x4C,  # LIGHTS  -> L (light)
    11: 0x50,  # WIPER   -> P (wipers)
    12: 0x45,  # ENGINE  -> E (engine)
    13: 0x46,  # HAZARD  -> F (flasher4way)
    14: 0x43,  # CRUISE  -> C (cruiectrl)
    15: 0x20,  # PARK BRK -> Space (parkingbrake)
}

EUROTRUCK_DPAD_VKS: dict[str, int] = {
    "up": 0x39,     # 9 -> Next camera (camcycle)
    "down": 0x31,   # 1 -> Interior camera (cam1)
    "left": 0x6F,   # Numpad / -> Look left (lookleft)
    "right": 0x6A,  # Numpad * -> Look right (lookright)
}

ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class _HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", _MOUSEINPUT),
        ("ki", _KEYBDINPUT),
        ("hi", _HARDWAREINPUT),
    ]


class _INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("union", _INPUT_UNION),
    ]


def _resolve_scan(vk: int) -> tuple[int, bool]:
    if os.name != "nt":
        return vk & 0xFF, vk in (0x6F,)
    ex = ctypes.windll.user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC_EX)
    if ex:
        return ex & 0xFF, ((ex >> 8) & 0xFF) in (0xE0, 0xE1)
    scan = ctypes.windll.user32.MapVirtualKeyW(vk, 0) & 0xFF
    return scan, vk in (0x6F,)


def _send_win32_scans(events: Iterable[tuple[int, bool, bool]]) -> None:
    if os.name != "nt":
        return
    items = []
    for scan, extended, is_up in events:
        if not scan:
            continue
        flags = KEYEVENTF_SCANCODE
        if extended:
            flags |= KEYEVENTF_EXTENDEDKEY
        if is_up:
            flags |= KEYEVENTF_KEYUP
        inp = _INPUT()
        inp.type = INPUT_KEYBOARD
        inp.union.ki = _KEYBDINPUT(0, scan, flags, 0, 0)
        items.append(inp)
    if not items:
        return
    arr = (_INPUT * len(items))(*items)
    ctypes.windll.user32.SendInput(len(items), arr, ctypes.sizeof(_INPUT))


class EuroTruckKeyMapper:
    """Tracks edge changes and emits DirectInput-compatible hardware scan codes."""

    def __init__(self, sender: Callable[[list[tuple[int, bool, bool]]], None] | None = None) -> None:
        self._sender = sender if sender is not None else _send_win32_scans
        self._active_vks: set[int] = set()
        self._scan_cache: dict[int, tuple[int, bool]] = {
            vk: _resolve_scan(vk)
            for vk in (*EUROTRUCK_BUTTON_VKS.values(), *EUROTRUCK_DPAD_VKS.values())
        }

    def apply(self, buttons: list | tuple, dpad: object) -> None:
        desired: set[int] = set()
        for idx, vk in EUROTRUCK_BUTTON_VKS.items():
            if idx < len(buttons) and bool(buttons[idx]):
                desired.add(vk)

        if isinstance(dpad, dict):
            for name, vk in EUROTRUCK_DPAD_VKS.items():
                if dpad.get(name):
                    desired.add(vk)
        elif isinstance(dpad, str):
            low = dpad.lower()
            for name, vk in EUROTRUCK_DPAD_VKS.items():
                if name in low:
                    desired.add(vk)

        self._sync(desired)

    def release_all(self) -> None:
        if self._active_vks:
            self._sync(set())

    def _sync(self, desired: set[int]) -> None:
        pressed = desired - self._active_vks
        released = self._active_vks - desired
        if not pressed and not released:
            return
        events: list[tuple[int, bool, bool]] = []
        for vk in sorted(released):
            scan, ext = self._scan_cache.get(vk, _resolve_scan(vk))
            events.append((scan, ext, True))
        for vk in sorted(pressed):
            scan, ext = self._scan_cache.get(vk, _resolve_scan(vk))
            events.append((scan, ext, False))
        self._active_vks = set(desired)
        try:
            self._sender(events)
        except Exception:
            pass
