# Changelog

## 0.1.0-beta.11 - ETS2 steering wheel recognition fix, iOS retirement & versioned builds

### Steering wheel & ETS2 recognition
- **ETS2 `controls.sii` wheel mode & conflict cleanup:** Fixed `c_relatsteer` staying enabled (`1.000000` relative gamepad steering instead of `0.000000` absolute steering wheel mode), forced `c_rsteersens` (`1.000000`) and `c_steer_func` (`0.000000`), normalized centered steering mix flags (`mix j_steer_c 1`), and stripped conflicting `derived(joy.*)` and legacy `joy.b*` bindings on `dsteerleft`, `dsteerright`, `dforward`, `dbackward`, `cstm_mod_1..6`, and action/gear mixes.
- **DirectInput8 vJoy detection & live readiness status:** Added a `dinput8.dll` enumeration fallback when `global_controls.sii` does not list `vJoy Device` yet, plus live `ets2` profile inspection exposed via `/status`, desktop cockpit UI, and web HUD.
- **Android steering stream & shifter animation fixes:** Included `gyroSteer` and `touchSteer` in `isAnyControlActive()` so steering-only motion streams at full `250Hz` (previously throttled to `50Hz`), synchronized sensor calibration with `onSensorChanged()`, and fixed `ControllerPad` shifter knob spring-back when gyro steering is enabled.

### Platform scope & versioned build management
- **iOS version terminated:** Removed the `ios/` Swift app and `.github/workflows/build-ios.yml` workflow; Pocket Controller now targets Android + Windows PC.
- **Single-source versioning & `builds/<version>/` archive:** `VERSION` now drives `android/app/build.gradle`, `pc/version.py` (`--add-data` bundled), `pc/build.bat` (`PocketController-PC-<version>.exe` + EXE version resource), and the new `build-all.ps1` pipeline writing `builds/<version>/`, `SHA256SUMS.txt`, `build-info.json`, `builds/latest.json`, and `builds/manifest.json`.

## 0.1.0-beta.10 - Zero-setup Euro Truck auto button & wheel mapping

### Windows PC companion

- **Automatic Euro Truck key mapping (`pc/keyboard_mapper.py`, ON by default):** in Euro Truck preset, all 16 truck buttons (`TRAIL` `T`, `IND L` `[`, `IND R` `]`, `HI-BEAM` `K`, `SHFT−` `LCtrl`, `SHFT+` `LShift`, `RET−` `;`, `RET+` `'`, `BEACON` `O`, `HORN` `H`, `LIGHTS` `L`, `WIPER` `P`, `ENGINE` `E`, `HAZARD` `F`, `CRUISE` `C`, `PARK BRK` `Space`) and the 4 `LOOK` D-pad directions (`9` cam cycle, `1` cab view, `Num /` look left, `Num *` look right) emit DirectInput-compatible hardware scan codes via Win32 `SendInput` automatically while holding raw controller button bits at `0` so partial game bindings never double-trigger.
- **1-Click ETS2 / ATS Wheel & Pedal Setup (`pc/ets2_autoconfig.py`):** added a desktop and web UI button (`POST /ets2_autoconfig`) that finds `profiles` and `steam_profiles` (`controls.sii`), backs them up to `controls.sii.pocketcontroller.bak`, selects `vJoy Device` or `Xbox 360`, calibrates steering/throttle/brake/clutch polarity (`c_jz*`/`c_ji*`), and strips conflicting `joy.b*` lines.

## 0.1.0-beta.9 - Euro Truck Simulator preset, truck wheel, paddles & gear shifter

### Android & iOS mobile apps

- **Euro Truck preset (`MODE_EUROTRUCK`):** selectable from the top HUD mode switcher (`Racepad` -> `Euro Truck` -> `Gamepad`) or directly from Setup (`Controller Preset`). Persisted across launches along with separate customizable layouts for Touch Wheel (`layout_eurotruck_v1`) and Gyro Steering (`layout_eurotruck_gyro_v1`).
- **Heavy 4-spoke Truck Steering Wheel & wider lock range:** added a 4-spoke amber/slate commercial truck steering wheel UI, extended steering lock options with `360°` and `450°` per side (`900°` total rotation, sensor & UI clamp up to `540°`).
- **Steering Column Paddles:** added sculpted left/right paddle controls (`◀ BLINK`, `BLINK ▶`, `RET −`, `RET +`) alongside a dedicated **2×5 Truck Switch Deck** (`ENGINE`, `CRUISE`, `LIGHTS`, `HI-BEAM`, `WIPER`, `HAZARD`, `AIR HORN`, `BEACON`, `TRAILER`, `PARK BRK` + `LOOK` D-pad).
- **Interactive Truck Gear Shifter (`R · N · D1..D12`):** added a draggable/tappable vertical shifter console with spring-return knob, tactile detent re-arming for rapid multi-gear shifts, live gear badge (`R` / `N` / `D1`–`D12`), and guaranteed `115ms` minimum shift pulse (`SHFT+` slot `5` / `SHFT−` slot `4`) plus hold support for binding in ETS2/ATS.

### Windows PC companion

- Added `eurotruck` mode support (`PCU1` binary UDP `mode_flag = 2` and JSON), widened `steer_deg` telemetry range to `±540°`, routed `eurotruck` through vJoy first (Auto driver), and updated the desktop Tkinter cockpit & web HUD to dynamically switch wheel visuals and 16-button labels (`TRAIL`, `IND R`, `IND L`, `H-BM`, `SHFT−`, `SHFT+`, `RET−`, `RET+`, `BEACN`, `HORN`, `LIGHT`, `WIPER`, `IGN`, `HAZRD`, `CRUSE`, `PARK`).

## 0.1.0-beta.8 - Native iOS app & macOS IPA build workflow

### iOS mobile app (`ios/`)

- Added native Swift iOS app (`iOS 15.0+`, locked landscape) with full feature parity: `CoreMotion` screen-axis steering-wheel rotation, `F1 Crisp` / `Balanced` / `Smooth` profiles, `45°–180°` lock range, `250Hz` `PCU1` binary `UDP` with `0ms` button/pedal edge wakeup, TCP fallback, auto-discovery (`8767`), silent reconnect, Gyro Racepad layout (hidden wheel + wide left Brake & right Gas), Touch Wheel Racepad, Xbox Gamepad, and drag-and-resize **Edit Layout Mode**.
- Added `.github/workflows/build-ios.yml` (`macos-15` + `xcodegen` + `xcodebuild`) to produce `PocketController-iOS.ipa` automatically on pushes to `main`.

## 0.1.0-beta.7 - Competitive F1 ultra-low-latency tuning

### Android mobile app

- **Binary `PCU1` UDP fast-path (`250Hz` active / `0ms` button & pedal edge wakeup):** added zero-allocation 68-byte binary UDP packets alongside `50Hz` idle heartbeats; gear shifts, button presses, and pedal taps transmit immediately without waiting on send-loop sleep.
- **Competitive F1 steering & pedal profiles:** added selectable **Steering & Response Feel** (**F1 Crisp** default with `22–85Hz` adaptive filter and `0.35°` deadzone, **Balanced**, and **Smooth**), added **`45°`** wheel lock option for rapid chicane turn-in, added **Instant 100% Tap Pedals (F1)** option in Setup, tuned default progressive pedals so the upper `22%` reaches `100%`, and offloaded haptic vibration calls off the touch/network path.

### Windows PC companion

- Added `struct`-decoded `PCU1` 68-byte binary UDP support, direct `XUSB_REPORT` writes in `Xbox360Device`, hot-path removal of redundant per-packet `vJoy` driver queries, background-threaded LAN address refresh, and Windows `1ms` multimedia timer resolution (`timeBeginPeriod(1)` + `ABOVE_NORMAL_PRIORITY_CLASS`).

## 0.1.0-beta.6 - Gyro Racepad layout with hidden wheel & wider left/right pedals

### Android mobile app

- **Gyro Racepad layout:** when **Steering Wheel Rotation** is enabled, the on-screen virtual steering wheel is automatically hidden so it does not clutter the left thumb zone; the **Brake** pedal moves to the left side and both **Brake** and **Gas** pedals widen (`~2.4x` wider) for comfortable two-thumb control.
- Added a compact live steering angle gauge inside the top `RACE` HUD pill when the virtual wheel is hidden, and saved custom gyro Racepad layouts separately (`layout_racepad_gyro_v1`) from touch-wheel Racepad and Gamepad layouts.

## 0.1.0-beta.5 - Stable auto-reconnect, smoother UDP streaming & customizable button layout

### Android mobile app

- **Dropped-connection resilience:** added low-latency `WifiManager.WifiLock` (`WIFI_MODE_FULL_LOW_LATENCY`), TCP `SO_KEEPALIVE`, active socket reader & ping/pong heartbeat, silent exponential-backoff auto-reconnect (`RECONNECTING…` HUD state), and moved socket disconnect from `onPause()` to `onStop()` so system overlays/notifications do not break active sessions.
- **Smoother low-latency response:** added authenticated UDP fast-path input streaming (`125Hz` active / `25Hz` idle, `4ms` immediate wake) with automatic TCP fallback, zero-allocation JSON serialization, tuned One-Euro steering filter (`9Hz` base cutoff, `0.0015` step resolution), smooth touch-to-gyro wheel blend synced to the PC, circular analog thumbstick clamping, and dedicated `L3`/`R3` buttons (eliminating accidental stick clicks on touch).
- **Customizable buttons (rearrange & resize):** added full **Edit Layout Mode** (`✎ EDIT` in the top bar or via Setup) for both Racepad and Gamepad modes — drag any button, pedal, stick, D-pad, or steering wheel to rearrange it, resize with the corner handle, 2-finger pinch, or `−`/`+` bar (`55%–200%`), toggle snap-to-grid with center guides, reset single items or full layouts, and persist layouts automatically.

### Windows PC companion

- Added authenticated UDP fast-path receiver (`port 8766`) alongside TCP pairing/keepalive (`SO_KEEPALIVE`, `SIO_KEEPALIVE_VALS`), sequence ordering to drop stale out-of-order datagrams, ping/pong dead-peer cleanup, explicit `bye` teardown, and a 3.5s grace window on transient drops so virtual controllers do not flicker off during auto-reconnect.
- Cached redundant `vJoy` and `Xbox 360 XInput` report writes to reduce driver overhead at 125Hz, and bumped desktop & web cockpit HUD polling to 60Hz (`16ms` when connected).

## 0.1.0-beta.4 - Smoother response & non-overlapping key bindings

### Android mobile app

- Fixed overlapping Racepad button slots: every control (`GEAR DOWN`, `GEAR UP`, `CAM`, `MAP`, `LIGHTS`, `HORN`, `WIPERS`, `IGN`, `HANDBRAKE`, `NITRO`, `CRUISE`, `PIT`, `A/B/X/Y`) now uses its own unique button slot (`0..15`) with zero shared triggers.
- Separated overlapping touch zones: moved `CAM`/`MAP` off the `GEAR UP` paddle in Racepad mode, spaced Left Stick and D-Pad cleanly in Gamepad mode, moved `VIEW`/`GUIDE`/`MENU` above Right Stick, separated Right Stick from `ABXY`, and locked active stick fingers by pointer ID.
- Enabled `TCP_NODELAY`, bumped input streaming to 100Hz with immediate wake on touch/steering changes, lowered pedal minimum floor to 4%, switched sensor filtering to velocity-adaptive smoothing, and removed double-filtering delay on the virtual wheel.

### Windows PC companion

- Removed overlapping XInput aliases (`HANDBRAKE`/`PIT` no longer trigger Xbox `GUIDE`, `NITRO`/`CRUISE` no longer overlap `D-Pad`, and `PADDLE` no longer duplicates `LB`/`RB`), while keeping all 16 buttons separate in vJoy.
- Enabled `TCP_NODELAY` on phone sockets and upgraded desktop/web cockpit polling from 6.6Hz (`150ms`) to 30Hz (`33ms`) over HTTP/1.1 keep-alive for smooth telemetry.

## 0.1.0-beta.3 - Realistic steering-wheel rotation

### Android mobile app

- Removed forward/back tilt steering (`orientation[2]`) and replaced it with true left/right phone steering-wheel rotation around the screen axis using `TYPE_GAME_ROTATION_VECTOR` quaternion swing-twist math.
- Added selectable wheel lock ranges (`60°`, `90°` default, `135°`, `180°` each side), responsive smoothing, and a `1.5°` center deadzone.
- Upgraded the virtual steering wheel with a 3-spoke GT wheel, thumb grips, 12 o'clock marker, synchronized arc gauge, circular finger-rotation touch drag, haptic center/lock cues, and smooth caster self-centering on release.

### Windows PC companion

- Synced desktop and web cockpit steering wheel displays with full wheel rotation angles (`steer_deg`, defaulting to `±90°`).

## 0.1.0-beta.2 - Full controller pre-release

### Android mobile app

- Added Gamepad and Racepad modes with two sticks, triggers, D-pad, sim controls, and a 16-button input packet.

### Windows PC companion

- Added selectable Auto, Xbox 360 XInput (ViGEmBus), and vJoy DirectInput output.
- Auto selects XInput for Gamepad mode and vJoy for Racepad mode when available, then falls back to the other available backend.
- Added sticks, triggers, clutch, handbrake, D-pad, and 16-button telemetry to the desktop and web cockpits.
- Expanded vJoy mapping to RX/RY, configured POV hats, and up to 16 buttons.
- Stale input and disconnect reset virtual controls; shutdown releases active devices.
- The standalone build includes the ViGEm client runtime but does not install ViGEmBus or vJoy.

### Known limits

- XInput exposes fewer independent button flags than the phone's 16-button protocol; extra paddle/gear controls are aliases. vJoy can expose 16 separate configured buttons.
- Phone-to-PC control still needs testing with a physical Android device on the target network.
- These are unsigned/debug-signed pre-release test builds.

## 0.1.0-beta.1 - First pre-release

This preview provides a two-part phone-to-PC game controller.

### Android mobile app

- Tilt steering with center calibration, or drag steering.
- Hold-to-use gas and brake pedals, plus A/B/X/Y buttons.
- Pair by local IPv4 address and six-digit PIN, or discover the PC automatically on the same network.

### Windows PC companion

- Desktop pairing screen and live input status.
- Steering, throttle, brake, and buttons map to a configured vJoy device.
- Input returns to neutral after a disconnect or stale phone data.
- PC presence is broadcast on the local network for automatic phone discovery.

### Known limits

- Use a trusted private Wi-Fi network. The session PIN and control stream are not encrypted on the LAN.
- Windows output requires vJoy to be installed and configured separately; only one program can own the selected device at a time.
- No Xbox/XInput output yet.
- Phone-to-PC control has not been live-tested with a connected Android device.
- This is a pre-release preview, not a production-ready release.

### Packaging

- The Android preview APK is debug-signed and intended for sideload testing, not Play Store distribution.
- The Windows executable is unsigned; Windows may show an unknown-publisher warning.
