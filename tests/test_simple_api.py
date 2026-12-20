from __future__ import annotations

import re

import pytest

from pywinui3.simple import (
    Button,
    CheckBox,
    Checkbutton,
    Entry,
    Frame,
    Label,
    LayoutError,
    ProgressBar,
    Progressbar,
    Scale,
    Separator,
    TextArea,
    Tk,
    Window,
)


def _xaml(window: Window) -> str:
    return window._build_root().render().xaml


def _tag_with_name(xaml: str, tag: str, name: str) -> str:
    match = re.search(rf'<{tag}\b[^>]*x:Name="{re.escape(name)}"[^>]*>', xaml)
    assert match is not None, f"missing <{tag}> named {name}"
    return match.group(0)


def test_tkinter_style_flow_builds_controls_and_command_updates_label() -> None:
    window = Window("Greeting", 640, 480)
    title = Label(window, "Hello", style="title", name="title").pack(fill="x", pady=(0, 8))
    name = Entry(window, placeholder="Name", name="name").pack(fill="x")
    result = Label(window, "Waiting", name="result").pack(fill="x")
    button = Button(
        window,
        "Say hi",
        accent=True,
        name="go",
        command=lambda: result.config(text=f"Hi, {name.get()}!"),
    ).pack(pady=8)

    xaml = _xaml(window)
    assert xaml.startswith("<ScrollViewer")
    assert "<TextBlock" in xaml and 'Content="Say hi"' in xaml
    assert 'x:Name="title"' in xaml and 'x:Name="name"' in xaml
    assert 'Text="Waiting"' in xaml and 'PlaceholderText="Name"' in xaml
    assert 'Style="{StaticResource AccentButtonStyle}"' in xaml
    assert 'FontSize="28"' in xaml
    assert title.cget("style") == "title" and title.cget("text") == "Hello"
    assert button.cget("accent") is True

    name.set("Jason")
    button.invoke()
    assert result.cget("text") == "Hi, Jason!"


def test_pack_rows_columns_alignment_and_fill() -> None:
    window = Window("Packing", 640, 480)
    Label(window, "top", name="top").pack()
    Button(window, "left1", name="left1").pack(side="left", padx=4)
    Button(window, "left2", name="left2").pack(side="left")
    Label(window, "after", name="after").pack(fill="x", pady=6)

    xaml = _xaml(window)
    assert xaml.count('Orientation="Horizontal"') == 1
    assert 'x:Name="left1"' in xaml and xaml.index('Content="left1"') < xaml.index(
        'Content="left2"'
    )
    assert 'Margin="4,0,4,0"' in xaml
    top_tag = _tag_with_name(xaml, "TextBlock", "top")
    after_tag = _tag_with_name(xaml, "TextBlock", "after")
    assert 'HorizontalAlignment="Left"' in top_tag
    assert 'HorizontalAlignment="Stretch"' in after_tag
    assert 'Margin="0,6,0,6"' in after_tag


def test_grid_layout_weights_sticky_and_span() -> None:
    window = Window("Grid", 640, 480)
    window.columnconfigure(0, weight=1)
    window.columnconfigure(1, weight=2)
    window.rowconfigure(1, weight=1)
    Label(window, "Name", name="grid_label").grid(row=0, column=0, sticky="w", padx=4)
    Entry(window, width=240, name="grid_entry").grid(row=0, column=1, sticky="we")
    Button(window, "Go", name="grid_button").grid(row=1, column=0, columnspan=2, sticky="e")

    xaml = _xaml(window)
    assert xaml.startswith("<ScrollViewer")
    assert '<ColumnDefinition Width="*"/>' in xaml
    assert xaml.count('<ColumnDefinition Width="2*"/>') == 1
    assert '<RowDefinition Height="Auto"/>' in xaml
    assert '<RowDefinition Height="*"/>' in xaml
    label_tag = _tag_with_name(xaml, "TextBlock", "grid_label")
    entry_tag = _tag_with_name(xaml, "TextBox", "grid_entry")
    button_tag = _tag_with_name(xaml, "Button", "grid_button")
    assert 'HorizontalAlignment="Left"' in label_tag
    assert 'Margin="4,0,4,0"' in label_tag
    assert 'HorizontalAlignment="Stretch"' in entry_tag
    assert 'Width="240"' not in entry_tag
    assert 'HorizontalAlignment="Right"' in button_tag
    assert 'Grid.ColumnSpan="2"' in xaml


def test_pack_and_grid_are_mutually_exclusive_per_container() -> None:
    window = Window()
    Label(window, "one").pack()
    with pytest.raises(LayoutError):
        Button(window, "two").grid()

    other = Window()
    Label(other, "one").grid()
    with pytest.raises(LayoutError):
        Button(other, "two").pack()

    first = Label(window, "three")
    first.pack()
    with pytest.raises(LayoutError):
        first.grid()


def test_pack_grid_and_window_option_validation() -> None:
    window = Window()
    label = Label(window, "x")
    with pytest.raises(ValueError):
        label.pack(side="right")
    with pytest.raises(ValueError):
        label.pack(fill="diagonal")
    with pytest.raises(ValueError):
        label.pack(padx=-1)
    with pytest.raises(ValueError):
        label.pack(padx=(1, 2, 3))
    with pytest.raises(ValueError):
        label.grid(row=-1)
    with pytest.raises(ValueError):
        label.grid(rowspan=0)
    with pytest.raises(ValueError):
        label.grid(sticky="center")
    with pytest.raises(ValueError):
        window.columnconfigure(-1, weight=1)
    with pytest.raises(ValueError):
        window.rowconfigure(0, weight=-1)
    with pytest.raises(ValueError):
        window.after(-5, lambda: None)
    with pytest.raises(ValueError):
        Window(width=100)
    with pytest.raises(ValueError):
        Window(height=100)
    with pytest.raises(ValueError):
        window.geometry("100x100")
    with pytest.raises(ValueError):
        window.geometry("not a geometry")


def test_window_title_geometry_after_and_destroy_before_mainloop() -> None:
    window = Window("Original", 640, 480)
    assert window.title() == "Original"
    assert window.geometry() == "640x480"
    assert window.title("Renamed") is None
    assert window.title() == "Renamed"
    window.geometry("800x600")
    assert window.geometry() == "800x600"
    assert window.fluent_window is None

    calls: list[str] = []
    token = window.after(100, lambda: calls.append("late"))
    cancelled = window.after(200, lambda: calls.append("cancelled"))
    window.after_cancel(cancelled)
    window.after_cancel(token)
    assert calls == []
    assert window._after_queue == []

    window.destroy()
    assert window.mainloop() == 0


def test_label_config_style_validation_and_cget() -> None:
    window = Window()
    label = Label(window, "old", style="body", name="label")
    label.config(text="new", style="title", size=32, bold=True, color="accent", wrap=False)
    assert label.cget("text") == "new"
    assert label.cget("style") == "title"
    assert label.cget("size") == 32.0
    assert label.cget("bold") is True
    assert label.cget("color") == "accent"
    assert label.cget("wrap") is False
    style = label._type_style()
    assert style.size == 32 and style.weight == "SemiBold"
    label.config(size=None, bold=None)
    assert label._type_style().name == "Title"
    with pytest.raises(ValueError):
        label.config(style="neon")
    with pytest.raises(ValueError):
        label.config(size=-4)
    with pytest.raises(ValueError):
        label.config(color="chartreuse")
    with pytest.raises(ValueError):
        label.config(shiny=True)
    with pytest.raises(ValueError):
        label.cget("shiny")


def test_button_invoke_command_and_config_state() -> None:
    window = Window()
    calls: list[str] = []
    button = Button(
        window,
        "Run",
        command=lambda: calls.append("run"),
        accent=True,
        flat=False,
        name="button",
    )
    button.invoke()
    button.invoke()
    assert calls == ["run", "run"]
    button.config(text="Done", state="disabled")
    assert button.cget("text") == "Done"
    assert button.cget("state") == "disabled"
    assert button.cget("accent") is True
    button.config(accent=False, flat=True, command=None)
    assert button.cget("accent") is False and button.cget("flat") is True
    button.invoke()
    assert calls == ["run", "run"]
    with pytest.raises(ValueError):
        button.config(state="sleeping")
    with pytest.raises(TypeError):
        Button(window, "bad", command="not callable")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        button.cget("missing")


def test_entry_text_editing_config_and_change_callback() -> None:
    window = Window()
    changes: list[str] = []
    entry = Entry(window, text="hello", placeholder="Name", on_change=changes.append)
    assert entry.get() == "hello"
    entry.insert("end", "!")
    entry.insert(0, ">")
    assert entry.get() == ">hello!"
    assert changes == []
    entry.delete(0)
    assert entry.get() == "hello!"
    entry.delete(5, "end")
    assert entry.get() == "hello"
    entry.delete(0, "end")
    assert entry.get() == ""
    entry.set("fresh")
    assert entry.get() == "fresh"
    entry.clear()
    assert entry.get() == ""

    entry._handle_change("typed")
    entry._handle_change("typed")
    assert changes == ["typed"]
    entry._handle_change("typed again")
    assert changes == ["typed", "typed again"]
    entry._handle_change("first\r\nsecond\rthird")
    assert entry.get() == "first\nsecond\nthird"
    assert changes[-1] == "first\nsecond\nthird"
    with pytest.raises(ValueError):
        entry.insert(1.5, "x")

    entry.config(text="via config", placeholder="Hint", state="readonly", on_change=None)
    assert entry.get() == "via config"
    assert entry.cget("placeholder") == "Hint"
    assert entry.cget("state") == "readonly"
    assert entry.cget("on_change") is None
    with pytest.raises(ValueError):
        entry.config(state="unknown")
    with pytest.raises(ValueError):
        entry.config(width=0)
    with pytest.raises(ValueError):
        entry.cget("missing")


def test_textarea_build_and_height_config() -> None:
    window = Window()
    area = TextArea(window, "line 1", height=4, name="area").pack(fill="x")
    xaml = _xaml(window)
    tag = _tag_with_name(xaml, "TextBox", "area")
    assert 'AcceptsReturn="True"' in tag
    assert 'TextWrapping="Wrap"' in tag
    assert 'MinHeight="100"' in tag
    assert area.get() == "line 1"
    assert area.cget("height") == 4
    area.config(height=7)
    assert area.cget("height") == 7
    with pytest.raises(ValueError):
        area.config(height=0)
    with pytest.raises(ValueError):
        TextArea(window, height=0)


def test_checkbutton_toggle_invoke_callbacks_and_config() -> None:
    window = Window()
    commands: list[str] = []
    changes: list[bool] = []
    check = Checkbutton(
        window,
        "Remember",
        command=lambda: commands.append("cmd"),
        on_change=changes.append,
    )
    assert check.get() is False
    check._handle_toggle(True)
    check._handle_toggle(True)
    assert check.get() is True
    assert changes == [True] and commands == ["cmd"]
    check.set(False)
    assert check.get() is False and changes == [True]
    check.toggle()
    assert check.get() is True and changes == [True]
    check.invoke()
    assert check.get() is False
    assert changes == [True, False]
    assert commands == ["cmd", "cmd"]
    check.config(text="Changed", state="disabled", checked=True)
    assert check.cget("text") == "Changed"
    assert check.cget("state") == "disabled"
    assert check.get() is True
    with pytest.raises(ValueError):
        check.config(state="bad")
    assert CheckBox is Checkbutton


def test_scale_snaps_values_validates_range_and_invokes_callbacks() -> None:
    window = Window()
    values: list[float] = []
    changes: list[float] = []
    scale = Scale(
        window,
        from_=0,
        to=10,
        value=3,
        step=2,
        label="Volume",
        command=values.append,
        on_change=changes.append,
    )
    scale.pack(fill="x")
    assert scale.get() == 4.0
    scale.set(7.9)
    assert scale.get() == 8.0
    assert values == [] and changes == []
    scale._handle_change(6.0)
    scale._handle_change(6.0)
    assert values == [6.0] and changes == [6.0]
    with pytest.raises(ValueError):
        scale.set(11)
    with pytest.raises(ValueError):
        scale.config(to=1)
    with pytest.raises(ValueError):
        scale.config(value=99)
    with pytest.raises(ValueError):
        scale.config(step=0)
    scale.config(from_=2, to=8, value=5, step=2, label=None)
    assert scale.cget("from_") == 2.0
    assert scale.cget("to") == 8.0
    assert scale.cget("value") == 6.0
    assert scale.cget("label") is None
    xaml = _xaml(window)
    assert 'Header="Volume"' not in xaml
    assert 'Maximum="8"' in xaml and 'StepFrequency="2"' in xaml
    with pytest.raises(ValueError):
        Scale(window, from_=10, to=0)
    with pytest.raises(ValueError):
        Scale(window, from_=0, to=10, value=11)


def test_progressbar_separator_and_aliases() -> None:
    window = Window()
    progress = Progressbar(window, value=20, maximum=100, name="progress").pack(fill="x")
    separator = Separator(window, name="sep").pack()
    xaml = _xaml(window)
    assert 'Minimum="0"' in xaml and 'Maximum="100"' in xaml and 'Value="20"' in xaml
    assert 'x:Name="sep"' in xaml
    assert ProgressBar is Progressbar
    assert Tk is Window
    progress.set(55)
    assert progress.get() == 55
    progress.config(value=75, maximum=200)
    assert progress.cget("value") == 75.0 and progress.cget("maximum") == 200.0
    with pytest.raises(ValueError):
        progress.set(201)
    with pytest.raises(ValueError):
        progress.config(maximum=0)
    with pytest.raises(ValueError):
        separator.config(text="nope")
    with pytest.raises(ValueError):
        separator.cget("anything")


def test_frame_children_clear_config_and_nested_layout() -> None:
    window = Window()
    frame = Frame(window, title="Panel", border=True, padding=12, spacing=8, name="frame")
    Button(frame, "A", name="a").pack(side="left")
    Button(frame, "B", name="b").pack(side="left")
    frame.pack(fill="x")
    assert len(frame.children) == 2
    assert frame.cget("title") == "Panel"
    assert frame.cget("padding") == 12
    xaml = _xaml(window)
    assert 'Text="Panel"' in xaml and 'Content="A"' in xaml and 'Content="B"' in xaml
    assert xaml.count('Orientation="Horizontal"') == 1
    assert 'Padding="12"' in xaml
    frame.config(title="Updated", border=False, padding=4)
    assert frame.cget("title") == "Updated"
    assert frame.cget("border") is False
    updated = frame._build().render().xaml
    assert 'Text="Updated"' in updated and "<Card" not in updated
    frame.clear()
    assert frame.children == ()
    cleared = frame._build().render().xaml
    assert "Updated" in cleared and 'Content="A"' not in cleared
    assert isinstance(frame.children, tuple)


def test_destroy_child_widget_removes_it_from_tree() -> None:
    window = Window()
    first = Label(window, "one", name="first").pack()
    second = Button(window, "two", name="second").pack()
    first.destroy()
    assert tuple(window.children) == (second,)
    xaml = _xaml(window)
    assert "one" not in xaml and 'x:Name="second"' in xaml
    second.destroy()
    assert window.children == ()
    assert _xaml(window).startswith("<ScrollViewer")
    with pytest.raises(TypeError):
        Label(None)  # type: ignore[arg-type]
