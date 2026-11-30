@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "APP_VERSION=0.1.0-beta.11"
if exist "..\VERSION" (
  for /f "usebackq tokens=1" %%V in ("..\VERSION") do set "APP_VERSION=%%V"
)

if not exist ".venv-build\Scripts\python.exe" (
  py -3 -m venv .venv-build
  if errorlevel 1 goto :failed
)

".venv-build\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto :failed

if not exist "work" mkdir "work"
".venv-build\Scripts\python.exe" -c "import pathlib, re; v = pathlib.Path('..', 'VERSION').read_text(encoding='utf-8').strip(); m = re.match(r'^(\d+)\.(\d+)\.(\d+)(?:-[A-Za-z]+\.?(\d+))?', v); nums = (int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4) or 0)) if m else (0, 1, 0, 0); content = f'''VSVersionInfo(\n  ffi=FixedFileInfo(filevers={nums}, prodvers={nums}, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),\n  kids=[StringFileInfo([StringTable('040904B0', [\n    StringStruct('CompanyName', 'Pocket Controller'),\n    StringStruct('FileDescription', 'Pocket Controller Windows Companion'),\n    StringStruct('FileVersion', '{v}'),\n    StringStruct('InternalName', 'PocketControllerPC'),\n    StringStruct('OriginalFilename', 'PocketController-PC-{v}.exe'),\n    StringStruct('ProductName', 'Pocket Controller PC'),\n    StringStruct('ProductVersion', '{v}')\n  ])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])]\n)\n'''; pathlib.Path('work', 'version_info.txt').write_text(content, encoding='utf-8')"
if errorlevel 1 goto :failed

".venv-build\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed --name "PocketController-PC-%APP_VERSION%" --version-file "work\version_info.txt" --add-data "..\VERSION;." --add-data "web;web" --add-binary "vgamepad\win\vigem\client\x64\ViGEmClient.dll;vgamepad\win\vigem\client\x64" --hidden-import vgamepad.api --hidden-import vgamepad.win.vigem_client --hidden-import vgamepad.win.virtual_gamepad desktop_app.py
if errorlevel 1 goto :failed

echo.
echo Build complete: %CD%\dist\PocketController-PC-%APP_VERSION%.exe
exit /b 0

:failed
echo.
echo PC app build failed. See the error above.
exit /b 1
