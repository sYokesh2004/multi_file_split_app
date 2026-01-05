from flask import Flask, render_template, jsonify, request
import os, shutil, time, logging, sys, threading, socket
import tkinter as tk
from tkinter import filedialog, messagebox

def resource_path(relative_path: str) -> str:
    """Resolve resource paths for dev + PyInstaller onefile."""
    try:
        base_path = sys._MEIPASS  # type: ignore[attr-defined]
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def app_base_dir() -> str:
    """Writable base dir (next to EXE when frozen, else next to app.py)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def find_free_port(preferred: int = 5000, host: str = "127.0.0.1") -> int:
    """Pick a usable port; avoids silent failure when 5000 is busy."""
    for port in range(preferred, preferred + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((host, port))
                return port
            except OSError:
                continue
    return preferred


def open_browser(url: str) -> None:
    """Open the default browser reliably on Windows."""
    try:
        os.startfile(url)  # type: ignore[attr-defined]
    except Exception:
        try:
            import webbrowser

            webbrowser.open(url)
        except Exception:
            pass


def set_windows_app_id() -> None:
    """Ensures the taskbar/alt-tab uses the EXE icon."""
    if os.name != "nt":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "ByteCraftex.FilesNest"
        )
    except Exception:
        pass


app = Flask(
    __name__,
    template_folder=resource_path("templates"),
    static_folder=resource_path("static"),
)
CANCEL_REQUESTED = False
ERROR_LOG = []


# ---------- Logging Setup ----------
LOG_DIR = os.path.join(app_base_dir(), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

# Log rotation: Keep max 5MB, archive old logs
LOG_FILE = os.path.join(LOG_DIR, "filenest.log")
MAX_LOG_SIZE = 5 * 1024 * 1024  # 5MB

def rotate_log_if_needed():
    if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > MAX_LOG_SIZE:
        if os.path.exists(LOG_FILE + ".old"):
            os.remove(LOG_FILE + ".old")
        os.rename(LOG_FILE, LOG_FILE + ".old")

rotate_log_if_needed()

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

def write_log(action, folder):
    logging.info(f"{action:<10} | {folder}")


def write_startup_log(message: str) -> None:
    try:
        logging.info(f"STARTUP    | {message}")
    except Exception:
        pass

# ---------- App ----------

FILE_TYPES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif"],
    "Videos": [".mp4", ".mkv", ".avi"],
    "Documents": [".pdf", ".docx", ".txt"],
    "Audio": [".mp3", ".wav"]
}

SELECTED_FOLDERS = []
OPERATIONS = []
OP_COUNTER = 1

# ---------- Core Logic ----------

def safe_move(src, dst):
    """Safely move a file with error handling and auto-rename on conflict"""
    try:
        base, ext = os.path.splitext(dst)
        counter = 1
        while os.path.exists(dst):
            dst = f"{base}({counter}){ext}"
            counter += 1

        shutil.move(src, dst)
        return True, None, dst
    except PermissionError:
        return False, "Permission denied", None
    except FileNotFoundError:
        return False, "File not found", None
    except Exception as e:
        return False, str(e), None

def organize_folder(folder_path):
    global OP_COUNTER, CANCEL_REQUESTED

    moves = []
    created_dirs = set()

    for item in os.listdir(folder_path):

        # Allow graceful cancel
        if CANCEL_REQUESTED:
            write_log("CANCELLED", folder_path)
            CANCEL_REQUESTED = False
            return

        src = os.path.join(folder_path, item)
        if os.path.isdir(src):
            continue

        ext = os.path.splitext(item)[1].lower()
        moved = False

        for category, extensions in FILE_TYPES.items():
            if ext in extensions:
                dst_dir = os.path.join(folder_path, category)
                if not os.path.exists(dst_dir):
                    os.makedirs(dst_dir)
                    created_dirs.add(dst_dir)

                dst = os.path.join(dst_dir, item)
                success, err, final_dst = safe_move(src, dst)

                if success:
                    moves.append({"from": final_dst, "to": src})
                else:
                    ERROR_LOG.append({"file": src, "error": err})

                moved = True
                break

        if not moved:
            dst_dir = os.path.join(folder_path, "Others")
            if not os.path.exists(dst_dir):
                os.makedirs(dst_dir)
                created_dirs.add(dst_dir)

            dst = os.path.join(dst_dir, item)
            success, err, final_dst = safe_move(src, dst)

            if success:
                moves.append({"from": final_dst, "to": src})
            else:
                ERROR_LOG.append({"file": src, "error": err})

    # If nothing moved, do not register operation
    if not moves:
        return

    op = {
        "id": OP_COUNTER,
        "folder": folder_path,
        "moves": moves,
        "created_dirs": list(created_dirs),
        "time": time.strftime("%Y-%m-%d %H:%M:%S")
    }

    OPERATIONS.append(op)
    write_log("ORGANIZE", folder_path)
    OP_COUNTER += 1


def choose_folders():
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    root.update()

    while True:
        folder = filedialog.askdirectory()
        if folder and folder not in SELECTED_FOLDERS:
            SELECTED_FOLDERS.append(folder)

        more = messagebox.askyesno("Add another?", "Add another folder?")
        if not more:
            break

    root.destroy()

# ---------- Routes ----------

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/organizer")
def organizer():
    return render_template("organizer.html")

@app.route("/choose-folders", methods=["POST"])
def choose_folders_route():
    choose_folders()
    return jsonify({"folders": SELECTED_FOLDERS})

@app.route("/remove-folder", methods=["POST"])
def remove_folder():
    path = request.json.get("path")
    if path in SELECTED_FOLDERS:
        SELECTED_FOLDERS.remove(path)
    return jsonify({"folders": SELECTED_FOLDERS})

@app.route("/run-organizer", methods=["POST"])
def run_organizer():
    selected = request.json.get("folders", [])
    done = []
    invalid = []

    for f in selected:
        if f in SELECTED_FOLDERS:
            if os.path.exists(f) and os.path.isdir(f):
                organize_folder(f)
                done.append(f)
                SELECTED_FOLDERS.remove(f)
            else:
                write_log("INVALID", f)
                invalid.append(f)
                SELECTED_FOLDERS.remove(f)

    return jsonify({
        "message": f"Organized {len(done)} folders" + (f", {len(invalid)} invalid" if invalid else ""),
        "done": done,
        "remaining": SELECTED_FOLDERS
    })

@app.route("/operations")
def operations():
    return jsonify({"operations": OPERATIONS})

@app.route("/undo-operation", methods=["POST"])
def undo_operation():
    op_id = request.json.get("id")

    op = next((o for o in OPERATIONS if o["id"] == op_id), None)
    if not op:
        return jsonify({"message": "Operation not found"})

    # Move files back
    for entry in reversed(op["moves"]):
        if os.path.exists(entry["from"]):
            shutil.move(entry["from"], entry["to"])

    # Remove empty created folders
    for folder in sorted(op["created_dirs"], reverse=True):
        if os.path.exists(folder) and not os.listdir(folder):
            os.rmdir(folder)

    OPERATIONS.remove(op)
    write_log("UNDO", op["folder"])
    return jsonify({"message": f"Undone operation {op_id} and cleaned folders"})

@app.route("/errors")
def errors():
    return jsonify({"errors": ERROR_LOG})

@app.route("/history")
def history_alias():
    return jsonify({"history": OPERATIONS})

@app.route("/cancel", methods=["POST"])
def cancel():
    global CANCEL_REQUESTED
    CANCEL_REQUESTED = True
    return jsonify({"message": "Cancel requested"})


@app.route("/shutdown", methods=["POST"])
def shutdown():
    """Stop the EXE/server. Closing the browser doesn't stop Flask."""
    shutdown_func = request.environ.get("werkzeug.server.shutdown")

    def _exit_soon():
        time.sleep(0.8)
        os._exit(0)

    # Ensure process exits even if Werkzeug shutdown is unavailable.
    threading.Thread(target=_exit_soon, daemon=True).start()

    if callable(shutdown_func):
        try:
            shutdown_func()
        except Exception:
            pass

    return jsonify({"message": "Shutting down"})

# ---------- Start ----------
if __name__ == "__main__":
    set_windows_app_id()
    host = "127.0.0.1"
    port = find_free_port(5000, host)
    url = f"http://{host}:{port}/"

    write_startup_log(f"Starting server on {url}")
    threading.Timer(0.8, lambda: open_browser(url)).start()
    app.run(host=host, port=port, debug=False, use_reloader=False)
