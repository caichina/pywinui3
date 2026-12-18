"""Private helper launched by test_winui_integration in its own process."""

from __future__ import annotations

import sys
from datetime import timedelta

from winrt.microsoft.ui.windowing import TitleBarTheme
from winrt.microsoft.ui.xaml.controls import TextBlock as NativeTextBlock

from pywinui3 import (
    Backdrop,
    Button,
    Card,
    FluentApp,
    FluentWindow,
    InfoBar,
    InfoBarSeverity,
    ScrollPage,
    Text,
    Theme,
    Typography,
    VStack,
)
from pywinui3._win32 import (
    get_dpi_for_window,
    get_dwm_dark_mode,
    hwnd_from_app_window,
    process_dpi_awareness,
    scale_for_dpi,
    thread_dpi_awareness,
)

_timer = None


def on_ready(window: FluentWindow) -> None:
    global _timer
    app_window = window.app_window
    hwnd = hwnd_from_app_window(app_window)
    dpi = get_dpi_for_window(hwnd)
    size = app_window.size
    expected = (scale_for_dpi(760, dpi), scale_for_dpi(560, dpi))
    print(
        f"DPI_STATE process_awareness={process_dpi_awareness()} "
        f"thread_awareness={thread_dpi_awareness()} dpi={dpi} "
        f"size={size.width}x{size.height} expected={expected[0]}x{expected[1]}",
        flush=True,
    )
    assert thread_dpi_awareness() == 2
    assert (size.width, size.height) == expected
    assert get_dwm_dark_mode(hwnd) is False
    assert app_window.title_bar.preferred_theme == TitleBarTheme.LIGHT
    print("READY", window.theme.value, window.backdrop.value, flush=True)
    assert window.find("headline").as_(NativeTextBlock).text == "Initial headline"
    window.set_text("headline", "Updated headline")
    assert window.find("headline").as_(NativeTextBlock).text == "Updated headline"
    window.set_theme(Theme.DARK)
    assert window.actual_theme is Theme.DARK
    assert get_dwm_dark_mode(hwnd) is True
    assert app_window.title_bar.preferred_theme == TitleBarTheme.DARK
    window.set_theme(Theme.LIGHT)
    assert window.actual_theme is Theme.LIGHT
    assert get_dwm_dark_mode(hwnd) is False
    assert app_window.title_bar.preferred_theme == TitleBarTheme.LIGHT
    print("CAPTION_THEME_OK", flush=True)
    window.set_backdrop(Backdrop.NONE)
    assert window.backdrop is Backdrop.NONE
    window.set_backdrop(Backdrop.MICA)
    assert window.backdrop is Backdrop.MICA
    print("ASSERTIONS_OK", flush=True)

    _timer = window.native.dispatcher_queue.create_timer()
    _timer.interval = timedelta(milliseconds=900)
    _timer.is_repeating = False

    def tick(_sender, _args) -> None:
        print("SMOKE_OK", flush=True)
        window.close()

    _timer.add_tick(tick)
    _timer.start()


app = FluentApp(
    title="PyWinUI3 Integration Smoke",
    width=760,
    height=560,
    theme=Theme.LIGHT,
    backdrop=Backdrop.MICA,
    brand_mark="T",
    content=ScrollPage(
        Text("Initial headline", Typography.TITLE, name="headline"),
        Card(
            VStack(
                Text("Integration content", Typography.SUBTITLE),
                Button("Action", name="action_button"),
                Text("A native TextBlock", name="body"),
                spacing=12,
            ),
            title="Smoke card",
        ),
        InfoBar("Ready", "Integration window is live", severity=InfoBarSeverity.SUCCESS),
        spacing=20,
        padding=28,
        max_width=680,
    ),
    on_ready=on_ready,
    on_error=lambda error: print(f"APP_ERROR {error!r}", flush=True),
)

if __name__ == "__main__":
    code = app.run()
    print(f"EXIT_CODE {code}", flush=True)
    sys.exit(code)
