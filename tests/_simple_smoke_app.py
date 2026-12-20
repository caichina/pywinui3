"""Private helper launched by test_simple_integration in its own process."""

from __future__ import annotations

import sys
import traceback

from winrt.microsoft.ui.xaml.controls import Button as NativeButton
from winrt.microsoft.ui.xaml.controls import ProgressBar as NativeProgressBar
from winrt.microsoft.ui.xaml.controls import Slider as NativeSlider
from winrt.microsoft.ui.xaml.controls import TextBlock as NativeTextBlock
from winrt.microsoft.ui.xaml.controls import TextBox as NativeTextBox
from winrt.microsoft.ui.xaml.controls import ToggleSwitch as NativeToggleSwitch
from winrt.system import unbox_string

from pywinui3.simple import (
    Button,
    Checkbutton,
    Entry,
    Frame,
    Label,
    Progressbar,
    Scale,
    TextArea,
    Window,
)
from pywinui3.theme import Theme

window = Window(
    "PyWinUI3 Simple API Smoke",
    width=760,
    height=680,
    theme=Theme.LIGHT,
    backdrop="mica",
    brand_mark="S",
    on_error=lambda error: print(f"APP_ERROR {type(error).__name__}: {error}", flush=True),
)

events: dict[str, object] = {"button": 0, "check": 0, "scale": [], "entry": []}


def on_run() -> None:
    events["button"] = int(events["button"]) + 1  # type: ignore[arg-type]
    result.config(text="Button clicked in Python")


def on_check() -> None:
    events["check"] = int(events["check"]) + 1  # type: ignore[arg-type]


def on_scale(value: float) -> None:
    events["scale"].append(value)  # type: ignore[union-attr]


status = Label(window, "Initial", name="status").pack(fill="x")
entry = Entry(
    window,
    placeholder="Type here",
    on_change=events["entry"].append,
    name="entry",  # type: ignore[union-attr]
).pack(fill="x")
result = Label(window, "No click yet", name="result").pack(fill="x")
button = Button(window, "Run", command=on_run, accent=True, name="run").pack(pady=4)
check = Checkbutton(window, "Remember", command=on_check, name="check").pack()
scale = Scale(window, from_=0, to=10, value=3, step=1, command=on_scale, name="scale").pack(
    fill="x"
)
progress = Progressbar(window, value=20, maximum=100, name="progress").pack(fill="x")
area = TextArea(window, placeholder="Notes", height=3, name="area").pack(fill="x")
row = Frame(window, title="Row of buttons", name="row")
Button(row, "A", name="a").pack(side="left")
Button(row, "B", name="b").pack(side="left")
row.pack(fill="x")


def assert_clean_start() -> None:
    fluent = window.fluent_window
    assert fluent is not None, "fluent_window not bound"
    assert window.title() == "PyWinUI3 Simple API Smoke", "title mismatch"
    assert fluent.find("status").as_(NativeTextBlock).text == "Initial", "status initial"
    assert fluent.find("entry").as_(NativeTextBox).text == "", "entry initial"
    assert fluent.find("check").as_(NativeToggleSwitch).is_on is False, "check initial"
    assert fluent.find("scale").as_(NativeSlider).value == 3, "scale initial"
    assert fluent.find("progress").as_(NativeProgressBar).value == 20, "progress initial"
    content = fluent.find("a").as_(NativeButton).content
    assert unbox_string(content) == "A", "button A content"
    print("SIMPLE_READY", flush=True)


def test_live_updates_and_dynamic_widgets() -> None:
    try:
        fluent = window.fluent_window
        assert fluent is not None

        status.config(text="Updated by config")
        assert fluent.find("status").as_(NativeTextBlock).text == "Updated by config"

        entry.set("hello")
        entry.insert("end", " world")
        assert entry.get() == "hello world"
        assert fluent.find("entry").as_(NativeTextBox).text == "hello world"
        entry.delete(0, 6)
        assert entry.get() == "world"
        assert fluent.find("entry").as_(NativeTextBox).text == "world"
        entry.config(placeholder="Changed hint")
        assert fluent.find("entry").as_(NativeTextBox).placeholder_text == "Changed hint"
        entry.config(state="readonly")
        assert fluent.find("entry").as_(NativeTextBox).is_read_only is True
        entry.config(state="normal")
        assert fluent.find("entry").as_(NativeTextBox).is_read_only is False

        button.invoke()
        assert events["button"] == 1
        assert result.cget("text") == "Button clicked in Python"
        assert fluent.find("result").as_(NativeTextBlock).text == "Button clicked in Python"
        button.config(text="Done", state="disabled")
        native_button = fluent.find("run").as_(NativeButton)
        assert unbox_string(native_button.content) == "Done"
        assert native_button.is_enabled is False
        button.config(state="normal")
        assert fluent.find("run").as_(NativeButton).is_enabled is True

        check.set(True)
        assert check.get() is True
        assert fluent.find("check").as_(NativeToggleSwitch).is_on is True
        assert events["check"] == 0
        check.invoke()
        assert check.get() is False
        assert events["check"] == 1
        assert fluent.find("check").as_(NativeToggleSwitch).is_on is False
        check.config(text="Changed check")
        assert unbox_string(fluent.find("check").as_(NativeToggleSwitch).header) == "Changed check"

        scale.set(7)
        assert scale.get() == 7
        assert fluent.find("scale").as_(NativeSlider).value == 7
        assert events["scale"] == []
        scale.config(to=20, value=10)
        assert scale.cget("to") == 20
        assert fluent.find("scale").as_(NativeSlider).maximum == 20
        assert fluent.find("scale").as_(NativeSlider).value == 10

        progress.set(55)
        assert progress.get() == 55
        assert fluent.find("progress").as_(NativeProgressBar).value == 55
        progress.config(value=70, maximum=200)
        assert fluent.find("progress").as_(NativeProgressBar).maximum == 200
        assert fluent.find("progress").as_(NativeProgressBar).value == 70

        area.set("multi\nline")
        area_text = fluent.find("area").as_(NativeTextBox).text
        assert area_text.replace("\r\n", "\n").replace("\r", "\n") == "multi\nline"
        assert area.get() == "multi\nline"
        area.config(height=4)
        assert area.cget("height") == 4

        window.title("Renamed")
        assert fluent.title == "Renamed"
        window.set_theme(Theme.DARK)
        assert fluent.actual_theme is Theme.DARK
        window.set_theme(Theme.LIGHT)
        assert fluent.actual_theme is Theme.LIGHT
        window.geometry("820x620")
        assert window.geometry() == "820x620"

        # Packing a new widget after the window is running must refresh the
        # native content and preserve the state of existing widgets.
        added = Label(window, "Added dynamically", name="added")
        added.pack(fill="x")
        assert fluent.find("added") is not None
        assert added._fluent_window is fluent
        assert fluent.find("status").as_(NativeTextBlock).text == "Updated by config"
        assert fluent.find("entry").as_(NativeTextBox).text == "world"
        assert window.fluent_window is fluent

        added.config(text="Changed dynamically")
        assert fluent.find("added").as_(NativeTextBlock).text == "Changed dynamically"
        print("SIMPLE_ASSERTIONS_OK", flush=True)
        window.after(100, finish)
    except BaseException:
        traceback.print_exc()
        print("SIMPLE_ASSERTIONS_FAILED", flush=True)
        window.destroy()
        raise


def finish() -> None:
    print("SIMPLE_SMOKE_OK", flush=True)
    window.destroy()


def begin_checks() -> None:
    try:
        assert_clean_start()
    except BaseException:
        traceback.print_exc()
        print("SIMPLE_ASSERTIONS_FAILED", flush=True)
        window.destroy()
        return
    test_live_updates_and_dynamic_widgets()


window.after(300, begin_checks)

if __name__ == "__main__":
    code = window.mainloop()
    print(f"EXIT_CODE {code}", flush=True)
    sys.exit(code)
