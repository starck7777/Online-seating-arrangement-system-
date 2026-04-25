from tkinter import Tk, messagebox

from desktop_app import launch_desktop_portal


if __name__ == "__main__":
    try:
        launch_desktop_portal()
    except Exception as err:
        root = Tk()
        root.withdraw()
        messagebox.showerror(
            "Exam Seating Desktop App",
            f"The Windows portal application could not start.\n\n{err}",
        )
        root.destroy()
        raise
