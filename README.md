# FilesNest

FilesNest is an offline file organizer with a clean UI and safe undo. It runs a local Flask server and uses native Windows dialogs for folder selection.

## Run the project (dev)

```powershell
# From the project root
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000/ (it should auto-open).

## Build Windows EXE

PowerShell script:

```powershell
# From the project root
.\build_exe.ps1
```

If PowerShell scripts are blocked on your PC (Execution Policy), use CMD instead:

```powershell
cmd /c .\build_exe.cmd
```

This creates `dist/FilesNest.exe`.

**Run the app (after building):**
- Double-click `dist/FilesNest.exe` (you do not need to run `build_exe.cmd` every time).
- It starts the local server; then open http://127.0.0.1:5000/ (or it may auto-open).

### Notes
- Logs are written to a `logs/` folder next to the EXE (or next to app.py when running from source).
- If you want a custom EXE icon, convert `static/img/FileNest_app_icon.png` to `.ico` and add `--icon static/img/FileNest_app_icon.ico` to the build command.
