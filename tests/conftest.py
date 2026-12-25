import tkinter as tk

import pytest


@pytest.fixture
def resize_window():
    """Wait for an exact client size within the window manager's limits."""
    def resize(window, width, height, position=""):
        # Windows accounts for decorations and the work area only after mapping.
        window.update()
        assert window.winfo_ismapped(), "Map the test window before measuring client limits"
        minimum = window.minsize()
        maximum = window.maxsize()
        target = tuple(
            max(low, min(requested, high))
            for requested, low, high in zip((width, height), minimum, maximum)
        )
        configured = tk.BooleanVar(window)

        def on_configure(event):
            if event.widget is window and (event.width, event.height) == target:
                configured.set(True)

        binding = window.bind("<Configure>", on_configure, add="+")
        timeout = window.after(2000, lambda: configured.set(True))
        try:
            window.geometry(f"{target[0]}x{target[1]}{position}")
            window.update()
            if not configured.get() and (window.winfo_width(), window.winfo_height()) != target:
                window.wait_variable(configured)
            window.update()
            actual = (window.winfo_width(), window.winfo_height())
            diagnostics = (
                f"requested={(width, height)}, target={target}, actual={actual}, "
                f"min={minimum}, max={maximum}, "
                f"screen={(window.winfo_screenwidth(), window.winfo_screenheight())}, "
                f"scaling={window.tk.call('tk', 'scaling')}"
            )
            print(diagnostics)
            assert actual == target, diagnostics
            return actual
        finally:
            window.after_cancel(timeout)
            window.unbind("<Configure>", binding)

    return resize
