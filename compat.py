# This compat.py is for fixing the compatibility issues between Mac and Windows.

import sys
import tkinter as tk

# Platform flags
IS_MAC     = sys.platform == "darwin"
IS_WINDOWS = sys.platform == "win32"
IS_LINUX   = sys.platform.startswith("linux")

# Cursor names
# "hand2" works on Windows/Linux; "pointinghand" is the native macOS name.
CURSOR_HAND = "pointinghand" if IS_MAC else "hand2"

# "size_nw_se" is Windows-only.  X11 (macOS & Linux) uses "bottom_right_corner".
CURSOR_RESIZE = "bottom_right_corner" if (IS_MAC or IS_LINUX) else "size_nw_se"

# "fleur" (four-arrow pan) is identical on all platforms. no alias needed.
CURSOR_MOVE = "fleur"

# Flat tk.Button factory

def flat_btn(parent, **kw) -> tk.Button:
    kw.setdefault("relief", "flat")
    kw.setdefault("bd", 0)
    kw.setdefault("overrelief", "flat")
    kw.setdefault("highlightthickness", 0)
    btn = tk.Button(parent, **kw)
    if IS_MAC:
        btn.configure(highlightbackground=kw.get("bg", "#ffffff"))
    return btn

# Cross-platform scroll helpers

def scroll_delta(event) -> int:
    if event.num == 4:      # Linux scroll up
        return -1
    if event.num == 5:      # Linux scroll down
        return 1
    if event.delta:
        return -int(event.delta / 120) or (-1 if event.delta > 0 else 1)
    return 0


def bind_mousewheel(widget, callback, recursive: bool = False):
    _bind(widget, callback)
    if recursive:
        for child in widget.winfo_children():
            _bind(child, callback)


def bind_mousewheel_all(widget, callback):
    widget.bind_all("<MouseWheel>", callback)
    if IS_LINUX:
        widget.bind_all("<Button-4>", callback)
        widget.bind_all("<Button-5>", callback)


def unbind_mousewheel_all(widget):
    widget.unbind_all("<MouseWheel>")
    if IS_LINUX:
        widget.unbind_all("<Button-4>")
        widget.unbind_all("<Button-5>")

def _bind(widget, callback):
    widget.bind("<MouseWheel>", callback)
    if IS_LINUX:
        widget.bind("<Button-4>", callback)
        widget.bind("<Button-5>", callback)


# Request popup scroll helpers

def request_scroll_delta(event) -> int:
    num = getattr(event, "num", None)
    delta = getattr(event, "delta", 0) or 0

    if num == 4:
        return -1
    if num == 5:
        return 1
    if delta:
        units = int(abs(delta) / 120) or 1
        return -units if delta > 0 else units
    return 0


def bind_request_mousewheel(widget, callback):
    _bind(widget, callback)
    for child in widget.winfo_children():
        bind_request_mousewheel(child, callback)


def make_popup(parent, title: str, width: int, height: int) -> tk.Toplevel:
    popup = tk.Toplevel()
    popup.withdraw()
    popup.title(title)
    popup.configure(bg="white")
    popup.resizable(False, False)
    sw = parent.winfo_screenwidth()
    sh = parent.winfo_screenheight()
    x = (sw - width) // 2
    y = (sh - height) // 2
    popup.geometry(f"{width}x{height}+{x}+{y}")
    popup.after(20, popup.deiconify)
    popup.after(30, popup.lift)
    return popup


def patch_ctk_toplevel_root(root) -> None:
    if not hasattr(root, "block_update_dimensions_event"):
        root.block_update_dimensions_event = lambda: None
    if not hasattr(root, "unblock_update_dimensions_event"):
        root.unblock_update_dimensions_event = lambda: None
