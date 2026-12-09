"""A desktop utility for erasing and restoring an iPhone in recovery mode."""

from queue import Empty, Queue
from threading import Thread
import tkinter as tk
from tkinter import messagebox, ttk
import webbrowser

from restore import RestoreError, detect_iphone, erase_and_restore, tool_path


RECOVERY_GUIDE = "https://support.apple.com/en-us/118430"
ACCOUNT_RECOVERY = "https://iforgot.apple.com/"
RECOVERY_BUTTONS = {
    "iPhone 8 and later, including SE (2nd/3rd generation)": "the side button",
    "iPhone 7 or 7 Plus": "Volume Down",
    "iPhone 6s and earlier, including SE (1st generation)": "the Home button",
}

BACKGROUND = "#f0f3f8"
INK = "#172b44"
MUTED = "#405674"


class RestoreApp:
    def __init__(self, root):
        self.root = root
        self.events = Queue()
        self.operation = None
        self.device = None
        root.title("Kaddam · iPhone Restore")
        root.geometry("790x740")
        root.minsize(680, 700)
        root.configure(background=BACKGROUND)
        root.protocol("WM_DELETE_WINDOW", self.close)

        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TFrame", background=BACKGROUND)
        style.configure("Card.TFrame", background="white")
        style.configure("TLabel", background="white", foreground=INK, font=("TkDefaultFont", 11))
        style.configure("Title.TLabel", background=BACKGROUND, font=("TkDefaultFont", 27, "bold"))
        style.configure("Subtitle.TLabel", background=BACKGROUND, foreground=MUTED)
        style.configure("Heading.TLabel", font=("TkDefaultFont", 14, "bold"))
        style.configure("Detail.TLabel", foreground=MUTED)
        style.configure("TButton", padding=(12, 7))
        style.configure("Erase.TButton", background="#a42238", foreground="white")
        style.map(
            "Erase.TButton",
            background=[("disabled", "#e4e7ed"), ("active", "#80182b")],
            foreground=[("disabled", MUTED)],
        )

        page = ttk.Frame(root, padding=(28, 21))
        page.pack(fill="both", expand=True)
        ttk.Label(page, text="iPhone Restore", style="Title.TLabel").pack(anchor="w")
        ttk.Label(page, text="Erase your iPhone and reinstall iOS over USB.", style="Subtitle.TLabel").pack(
            anchor="w", pady=(3, 17)
        )

        recovery = ttk.Frame(page, style="Card.TFrame", padding=(17, 12))
        recovery.pack(fill="x", pady=(0, 9))
        ttk.Label(recovery, text="Enter recovery mode", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(recovery, text="iPhone model").pack(anchor="w", pady=(7, 2))
        self.model = ttk.Combobox(recovery, values=list(RECOVERY_BUTTONS), state="readonly", width=55)
        self.model.current(0)
        self.model.pack(fill="x")
        self.model.bind("<<ComboboxSelected>>", self.update_instructions)
        self.instructions = ttk.Label(recovery, style="Detail.TLabel", wraplength=590)
        self.instructions.pack(anchor="w", pady=(8, 5))
        self.update_instructions()
        ttk.Button(recovery, text="Apple recovery guide", command=lambda: webbrowser.open(RECOVERY_GUIDE)).pack(
            anchor="w"
        )

        controls = ttk.Frame(page, style="Card.TFrame", padding=(17, 12))
        controls.pack(fill="x", pady=(0, 9))
        ttk.Label(controls, text="Detect and restore", style="Heading.TLabel").pack(anchor="w")
        self.status = ttk.Label(controls, text="Connect one iPhone in recovery mode.", wraplength=560)
        self.status.pack(anchor="w", pady=(5, 6))
        actions = ttk.Frame(controls, style="Card.TFrame")
        actions.pack(fill="x")
        self.detect_button = ttk.Button(actions, text="Detect iPhone", command=self.detect)
        self.detect_button.pack(side="left")
        self.restore_button = ttk.Button(
            actions, text="Erase & Restore", command=self.confirm_restore, style="Erase.TButton", state="disabled"
        )
        self.restore_button.pack(side="left", padx=(8, 0))
        ttk.Button(
            actions, text="Recover Apple Account", command=lambda: webbrowser.open(ACCOUNT_RECOVERY)
        ).pack(side="right")
        ttk.Label(
            controls,
            text="If Activation Lock appears at setup, sign in with the Apple Account linked to the iPhone.",
            style="Detail.TLabel",
            wraplength=550,
        ).pack(anchor="w", pady=(7, 0))

        log_card = ttk.Frame(page, style="Card.TFrame", padding=(17, 12))
        log_card.pack(fill="both", expand=True)
        ttk.Label(log_card, text="Restore log", style="Heading.TLabel").pack(anchor="w", pady=(0, 6))
        scroll = ttk.Scrollbar(log_card)
        scroll.pack(side="right", fill="y")
        self.log = tk.Text(
            log_card, height=5, wrap="word", state="disabled", background="#182a40",
            foreground="#e0ebfa", font="TkFixedFont", padx=10, pady=8, relief="flat",
            yscrollcommand=scroll.set,
        )
        self.log.pack(fill="both", expand=True)
        scroll.configure(command=self.log.yview)
        self.write_log("Restore progress will appear here.")
        self.root.after(100, self.read_events)

    def update_instructions(self, _event=None):
        button = RECOVERY_BUTTONS[self.model.get()]
        self.instructions.configure(
            text=f"Turn off your iPhone. With the cable connected to your computer, plug it into "
                 f"the iPhone while holding {button}. Keep holding past the Apple logo until you "
                 "see a cable and computer."
        )

    def write_log(self, line):
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def start(self, operation, status, action):
        self.operation = operation
        self.status.configure(text=status)
        self.update_buttons()

        def worker():
            try:
                result = action()
            except (RestoreError, OSError) as error:
                self.events.put(("error", str(error)))
            else:
                self.events.put(("done", result))

        Thread(target=worker).start()

    def detect(self):
        if self.operation:
            return
        self.device = None

        def check_usb():
            device = detect_iphone()
            tool_path("idevicerestore")
            return device

        self.start("detect", "Checking USB for an iPhone in recovery mode…", check_usb)

    def confirm_restore(self):
        if self.operation or self.device is None:
            return
        device = self.device
        confirmed = messagebox.askyesno(
            "Erase this iPhone?",
            f"Erase all data on {device.name} (ID ending in {device.ecid[-6:]}) and reinstall iOS?\n\n"
            "This cannot be undone. Keep the iPhone connected until the restore finishes.",
            icon="warning", default="no", parent=self.root,
        )
        if confirmed:
            self.device = None
            self.write_log(f"Starting restore for {device.name}.")
            self.start(
                "restore", "Restoring iOS. Keep your iPhone connected.",
                lambda: erase_and_restore(device, lambda line: self.events.put(("log", line))),
            )

    def read_events(self):
        for _ in range(100):
            try:
                kind, result = self.events.get_nowait()
            except Empty:
                break
            if kind == "log":
                self.write_log(result)
            elif kind == "error":
                self.operation = None
                self.status.configure(text=result)
                self.write_log(result)
            elif self.operation == "detect":
                self.operation = None
                self.device = result
                self.status.configure(text=f"{result.name} · Recovery mode · ID ending in {result.ecid[-6:]}")
            else:
                self.operation = None
                self.status.configure(text="Restore finished. Wait for Hello to appear on your iPhone.")
                self.write_log("Restore tool completed successfully.")
        self.update_buttons()
        self.root.after(100, self.read_events)

    def update_buttons(self):
        self.detect_button.configure(state="disabled" if self.operation else "normal")
        self.restore_button.configure(state="normal" if self.device and not self.operation else "disabled")

    def close(self):
        if self.operation == "restore":
            messagebox.showinfo("Restore in progress", "Keep this window open until the restore finishes.")
        else:
            self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    RestoreApp(root)
    root.mainloop()
