import subprocess
import sys
from pathlib import Path
from tkinter import BOTH, LEFT, RIGHT, X, Button, Frame, Label, PhotoImage, StringVar, Tk

ICON_PPM = """P3
16 16
255
123 44 191 123 44 191 123 44 191 123 44 191 255 183 3 255 183 3 255 183 3 255 183 3 0 180 216 0 180 216 0 180 216 0 180 216 255 107 53 255 107 53 255 107 53 255 107 53
123 44 191 123 44 191 123 44 191 123 44 191 255 183 3 255 183 3 255 183 3 255 183 3 0 180 216 0 180 216 0 180 216 0 180 216 255 107 53 255 107 53 255 107 53 255 107 53
123 44 191 123 44 191 123 44 191 123 44 191 255 183 3 255 183 3 255 183 3 255 183 3 0 180 216 0 180 216 0 180 216 0 180 216 255 107 53 255 107 53 255 107 53 255 107 53
123 44 191 123 44 191 123 44 191 123 44 191 255 183 3 255 183 3 255 183 3 255 183 3 0 180 216 0 180 216 0 180 216 0 180 216 255 107 53 255 107 53 255 107 53 255 107 53
255 107 53 255 107 53 255 107 53 255 107 53 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255 255
255 107 53 255 107 53 255 107 53 255 107 53 255 255 255 123 44 191 123 44 191 123 44 191 123 44 191 255 183 3 255 183 3 255 183 3 255 183 3 255 255 255 0 180 216 0 180 216
255 107 53 255 107 53 255 107 53 255 107 53 255 255 255 123 44 191 123 44 191 123 44 191 123 44 191 255 183 3 255 183 3 255 183 3 255 183 3 255 255 255 0 180 216 0 180 216
255 107 53 255 107 53 255 107 53 255 107 53 255 255 255 123 44 191 123 44 191 123 44 191 123 44 191 255 183 3 255 183 3 255 183 3 255 183 3 255 255 255 0 180 216 0 180 216
255 107 53 255 107 53 255 107 53 255 107 53 255 255 255 123 44 191 123 44 191 123 44 191 123 44 191 255 183 3 255 183 3 255 183 3 255 183 3 255 255 255 0 180 216 0 180 216
0 180 216 0 180 216 0 180 216 0 180 216 255 255 255 255 107 53 255 107 53 255 107 53 255 107 53 255 255 255 123 44 191 123 44 191 123 44 191 123 44 191 255 255 255 255 183 3
0 180 216 0 180 216 0 180 216 0 180 216 255 255 255 255 107 53 255 107 53 255 107 53 255 107 53 255 255 255 123 44 191 123 44 191 123 44 191 123 44 191 255 255 255 255 183 3
0 180 216 0 180 216 0 180 216 0 180 216 255 255 255 255 107 53 255 107 53 255 107 53 255 107 53 255 255 255 123 44 191 123 44 191 123 44 191 123 44 191 255 255 255 255 183 3
0 180 216 0 180 216 0 180 216 0 180 216 255 255 255 255 107 53 255 107 53 255 107 53 255 107 53 255 255 255 123 44 191 123 44 191 123 44 191 123 44 191 255 255 255 255 183 3
255 183 3 255 183 3 255 183 3 255 183 3 0 180 216 0 180 216 0 180 216 0 180 216 255 107 53 255 107 53 255 107 53 255 107 53 123 44 191 123 44 191 123 44 191 123 44 191
255 183 3 255 183 3 255 183 3 255 183 3 0 180 216 0 180 216 0 180 216 0 180 216 255 107 53 255 107 53 255 107 53 255 107 53 123 44 191 123 44 191 123 44 191 123 44 191
255 183 3 255 183 3 255 183 3 255 183 3 0 180 216 0 180 216 0 180 216 0 180 216 255 107 53 255 107 53 255 107 53 255 107 53 123 44 191 123 44 191 123 44 191 123 44 191
"""


class DesktopLauncher:
    def __init__(self):
        self.root = Tk()
        self.root.title("Exam Seating Launcher")
        self.root.geometry("560x300")
        self.root.minsize(520, 280)
        self.root.configure(bg="#fff7ec")
        self.status_text = StringVar(value="Open the full desktop app directly.")
        self.icon_image = PhotoImage(data=ICON_PPM, format="PPM")
        self.root.iconphoto(True, self.icon_image)
        self._build_ui()

    def _build_ui(self):
        wrapper = Frame(self.root, bg="#fff7ec", padx=24, pady=24)
        wrapper.pack(fill=BOTH, expand=True)

        panel = Frame(wrapper, bg="white", padx=20, pady=20)
        panel.pack(fill=BOTH, expand=True)

        Label(panel, text="Exam Seating Launcher", bg="white", fg="#7b2cbf", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        Label(
            panel,
            text="Use this launcher only if you want a small control window. The main app now opens the exact portal UI in its own desktop window.",
            bg="white",
            fg="#4e4661",
            font=("Segoe UI", 10),
            wraplength=460,
            justify=LEFT,
        ).pack(anchor="w", pady=(10, 16))

        Label(panel, textvariable=self.status_text, bg="white", fg="#1f1534", font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 18))

        actions = Frame(panel, bg="white")
        actions.pack(fill=X)

        Button(
            actions,
            text="Open Portal App",
            command=self.open_app,
            bg="#ff6b35",
            fg="white",
            relief="flat",
            padx=16,
            pady=10,
            font=("Segoe UI", 10, "bold"),
        ).pack(side=LEFT)

        Button(
            actions,
            text="Exit",
            command=self.root.destroy,
            bg="#7b2cbf",
            fg="white",
            relief="flat",
            padx=16,
            pady=10,
            font=("Segoe UI", 10, "bold"),
        ).pack(side=RIGHT)

    def open_app(self):
        self.status_text.set("Opening desktop portal...")
        self.root.after(100, self.root.destroy)
        subprocess.Popen([sys.executable, str(Path(__file__).resolve().parent / "desktop_app.py")])

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    DesktopLauncher().run()
