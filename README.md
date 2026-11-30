# Pocket Controller

**Version:** 0.1.0-beta.11 (pre-release)

An original phone-to-PC game controller inspired by Gyropad's workflow. The Android app sends Racepad, Euro Truck, or Gamepad input to the Windows companion over a local network. The PC can expose a virtual Xbox 360 XInput controller or a vJoy DirectInput device.

## Apps

- **Android:** Racepad mode (steering, pedals, clutch, handbrake, gears and 16 controls), Euro Truck preset (truck wheel up to `±450°` lock, blinker & retarder paddles, truck switches, and interactive `R · N · D1..D12` gear shifter), Gamepad mode (two sticks, triggers, D-pad and 16 controls), and local-network pairing.
- **Windows PC:** desktop and web cockpits, automatic discovery, live input display with preset-aware button labels, ETS2 profile auto-configuration & readiness diagnostics, and selectable Auto, Xbox 360 XInput, or vJoy Sim Wheel output.

## Versioned Builds

The single source of truth for the app version is [VERSION](VERSION). Running the unified build script compiles both platforms and archives versioned artifacts under `builds/<version>/`:

```powershell
powershell -ExecutionPolicy Bypass -File .\build-all.ps1
```

Outputs created per version:
- `builds/<version>/PocketController-Android-<version>.apk`
- `builds/<version>/PocketController-PC-<version>.exe`
- `builds/<version>/SHA256SUMS.txt` and `builds/<version>/build-info.json`
- `builds/latest.json` and `builds/manifest.json` (index of all local builds by version)

Individual builds are also available:
- Android APK: run `android\gradlew.bat -p android assembleDebug` (`android\app\build\outputs\apk\debug\PocketController-Android-<version>-debug.apk`).
- Windows companion: run `pc\build.bat` (`pc\dist\PocketController-PC-<version>.exe`).

## Connect

1. For Xbox-style game support, install ViGEmBus. For simulator output, install/configure vJoy device 1 with X/Y/Z, optional RX/RY and a POV hat, and up to 16 buttons. The app does not install drivers.
2. Close another program if it already owns vJoy device 1.
3. Run the PC app and note the LAN address and pairing PIN.
4. Open the Android app on the same trusted private Wi-Fi network. It can auto-detect the PC; you can also enter its address and PIN manually.
5. Tap **Center** with the phone held in its neutral position, then keep both apps open.

The receiver pairs over local TCP and streams low-latency inputs over UDP (with automatic TCP fallback and reconnect), supporting one phone at a time. It does not change Firewall settings. Auto selects XInput for Gamepad mode and vJoy for Racepad / Euro Truck modes when available, with fallback to the other installed backend. See [CHANGELOG.md](CHANGELOG.md) for pre-release limits.
