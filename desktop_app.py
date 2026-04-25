import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path
from tkinter import Tk, messagebox

try:
    import webview
except ImportError:  # pragma: no cover
    webview = None

BASE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = BASE_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import run_app  # noqa: E402


def find_free_port(start_port=5000, attempts=25):
    for port in range(start_port, start_port + attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("No free local port was found for the desktop app.")


def wait_for_server(host, port, timeout=20):
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(1)
            if sock.connect_ex((host, port)) == 0:
                return True
        time.sleep(0.25)
    return False


def launch_desktop_portal():
    host = "127.0.0.1"
    port = find_free_port()
    url = f"http://{host}:{port}"

    server_thread = threading.Thread(
        target=run_app,
        kwargs={"host": host, "port": port, "debug": False},
        daemon=True,
    )
    server_thread.start()

    if not wait_for_server(host, port):
        raise RuntimeError("The internal portal server did not start in time.")

    if webview is None:
        webbrowser.open(url)
        keep_alive = Tk()
        keep_alive.title("Exam Seating Desktop App")
        keep_alive.withdraw()
        messagebox.showinfo(
            "Exam Seating Desktop App",
            "pywebview is not installed, so the portal was opened in your browser.\n\nKeep this process running while you use the app.",
            parent=keep_alive,
        )
        keep_alive.mainloop()
        return

    webview.create_window(
        "Exam Seating Desktop App",
        url,
        width=1380,
        height=900,
        min_size=(1100, 720),
    )
    webview.start()


if __name__ == "__main__":
    try:
        launch_desktop_portal()
    except Exception as err:
        root = Tk()
        root.withdraw()
        messagebox.showerror(
            "Exam Seating Desktop App",
            f"The desktop portal could not start.\n\n{err}",
        )
        root.destroy()
        raise
