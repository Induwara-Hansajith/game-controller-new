# Pocket Controller

**Version:** 0.1.0-beta.10 (pre-release)

An original phone-to-PC game controller inspired by Gyropad's workflow. The mobile app sends Racepad, Euro Truck, or Gamepad input to the Windows companion over a local network. The PC can expose a virtual Xbox 360 XInput controller or a vJoy DirectInput device.

## Apps

- **iOS (iPhone/iPad):** native Swift app in `ios/` with `CoreMotion` steering-wheel rotation, `250Hz` `PCU1` UDP, F1 profiles, Gyro/Wheel Racepad, Euro Truck cockpit preset (4-spoke truck wheel, column paddles, truck switch deck, interactive shifter), Xbox Gamepad, and customizable button layout; built on macOS via `.github/workflows/build-ios.yml`.
- **Android:** Racepad mode (steering, pedals, clutch, handbrake, gears and 16 controls), Euro Truck preset (truck wheel up to `±450°` lock, blinker & retarder paddles, truck switches, and interactive `R · N · D1..D12` gear shifter), Gamepad mode (two sticks, triggers, D-pad and 16 controls), and local-network pairing.
- **Windows PC:** desktop and web cockpits, automatic discovery, live input display with preset-aware button labels, and selectable Auto, Xbox 360 XInput, or vJoy Sim Wheel output.

## Build

- Android APK: open `android/` in Android Studio, or run `android/gradlew.bat -p android assembleDebug` from the repository root. The APK is written to `android/app/build/outputs/apk/debug/app-debug.apk`.
- iOS IPA: push to `main` (or trigger **Build iOS IPA** in GitHub Actions) to build `PocketController-iOS.ipa` on macOS for AltStore/SideStore/Sideloadly or Xcode.
- Windows companion: run `pc/build.bat` on Windows. It creates `pc/dist/PocketControllerPC.exe`.

## Connect

1. For Xbox-style game support, install ViGEmBus. For simulator output, install/configure vJoy device 1 with X/Y/Z, optional RX/RY and a POV hat, and up to 16 buttons. The app does not install drivers.
2. Close another program if it already owns vJoy device 1.
3. Run the PC app and note the LAN address and pairing PIN.
4. Open the Android app on the same trusted private Wi-Fi network. It can auto-detect the PC; you can also enter its address and PIN manually.
5. Tap **Center** with the phone held in its neutral position, then keep both apps open.

The receiver pairs over local TCP and streams low-latency inputs over UDP (with automatic TCP fallback and reconnect), supporting one phone at a time. It does not change Firewall settings. Auto selects XInput for Gamepad mode and vJoy for Racepad / Euro Truck modes when available, with fallback to the other installed backend. See [CHANGELOG.md](CHANGELOG.md) for pre-release limits.
