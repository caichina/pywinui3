"""Application bootstrap for Python WinUI 3 apps."""

from __future__ import annotations

import logging
import sys
from collections.abc import Callable

from typing_extensions import override
from winrt.microsoft.ui.xaml import (
    Application,
    ApplicationInitializationCallbackParams,
    LaunchActivatedEventArgs,
    Window,
)
from winrt.microsoft.ui.xaml.controls import XamlControlsResources
from winrt.microsoft.ui.xaml.markup import IXamlMetadataProvider, IXamlType, XmlnsDefinition
from winrt.microsoft.ui.xaml.xamltypeinfo import XamlControlsXamlMetaDataProvider
from winrt.microsoft.windows.applicationmodel.dynamicdependency.bootstrap import (
    InitializeOptions,
    initialize,
)
from winrt.runtime import ApartmentType, init_apartment
from winrt.system import Array
from winrt.windows.ui.xaml.interop import TypeKind, TypeName

from ._win32 import enable_per_monitor_dpi_awareness
from .components import Widget
from .theme import Backdrop, Theme
from .window import FluentWindow

logger = logging.getLogger("pywinui3")


class _ApplicationBridge(Application, IXamlMetadataProvider):
    """The WinRT Application subclass required by WinUI 3."""

    def __init__(self, owner: FluentApp) -> None:
        super().__init__()
        self._owner = owner
        self._provider = XamlControlsXamlMetaDataProvider()

    @override
    def _on_launched(self, args: LaunchActivatedEventArgs) -> None:
        try:
            self.resources.merged_dictionaries.append(XamlControlsResources())
        except Exception as error:
            self._owner._fail_launch(error)
            self.exit()
            return
        try:
            self._owner._launch_ui()
        except Exception as error:
            self._owner._fail_launch(error)
            try:
                self.exit()
            except Exception:
                logger.exception("Could not exit the WinUI application after a launch failure.")

    @override
    def get_xaml_type(self, type: TypeName | tuple[str, TypeKind]) -> IXamlType:
        return self._provider.get_xaml_type(type)

    @override
    def get_xaml_type_by_full_name(self, full_name: str) -> IXamlType:
        return self._provider.get_xaml_type_by_full_name(full_name)

    @override
    def get_xmlns_definitions(self) -> Array[XmlnsDefinition]:
        return self._provider.get_xmlns_definitions()


class FluentApp:
    """Bootstraps the Windows App Runtime and hosts one Fluent window.

    Subclass :class:`FluentApp` and override :meth:`build` for a typed, reusable
    application, or pass ``content`` and ``on_ready`` callbacks to the
    constructor for a compact script.

    Example
    -------
    ::

        app = FluentApp(title="Hello", content=Card(Text("Hello, Fluent!")))
        app.run()
    """

    def __init__(
        self,
        *,
        title: str = "PyWinUI3",
        width: int = 1120,
        height: int = 720,
        min_width: int | None = 720,
        min_height: int | None = 520,
        theme: Theme | str = Theme.SYSTEM,
        backdrop: Backdrop | str = Backdrop.MICA,
        custom_title_bar: bool = True,
        brand_mark: str = "P",
        center: bool = True,
        content: Widget | str | Callable[[FluentWindow], Widget | str | None] | None = None,
        on_ready: Callable[[FluentWindow], None] | None = None,
        on_error: Callable[[BaseException], None] | None = None,
        on_closed: Callable[[], None] | None = None,
    ) -> None:
        self.title = str(title)
        self.width = int(width)
        self.height = int(height)
        self.min_width = min_width
        self.min_height = min_height
        self.theme = Theme(theme)
        self.backdrop = Backdrop(backdrop)
        self.custom_title_bar = bool(custom_title_bar)
        self.brand_mark = brand_mark
        self.center = bool(center)
        self._content = content
        self._on_ready = on_ready
        self._on_error = on_error
        self._on_closed = on_closed
        self.window: FluentWindow | None = None
        self.exit_code = 0
        self._bridge: _ApplicationBridge | None = None
        self._started = False

    def build(self, window: FluentWindow) -> Widget | str | None:
        """Return the window's initial content.

        Override this in a subclass. The default implementation returns the
        constructor's ``content`` (calling it with the window if it is a plain
        function).
        """

        content = self._content
        if callable(content) and not isinstance(content, Widget):
            return content(window)
        return content

    def run(self) -> int:
        """Initialize WinUI 3, open the window and block until it closes."""

        if self._started:
            raise RuntimeError("FluentApp.run() can only be called once per app instance.")
        if sys.platform != "win32":
            raise RuntimeError("PyWinUI3 requires Windows 11 and the Windows App Runtime.")
        self._started = True
        # Must run before WinUI creates any HWND. Python is DPI-unaware by
        # default, which makes Windows bitmap-scale the whole UI on 125%+ displays.
        if not enable_per_monitor_dpi_awareness():
            logger.warning(
                "Per-monitor DPI awareness could not be enabled; "
                "the window may be bitmap-scaled on high-DPI displays."
            )
        init_apartment(ApartmentType.SINGLE_THREADED)
        with initialize(options=InitializeOptions.ON_NO_MATCH_SHOW_UI):
            Application.start(self._application_started)
        return self.exit_code

    def exit(self) -> None:
        """Ask the WinUI message loop to exit."""

        if self._bridge is not None:
            self._bridge.exit()

    def _application_started(self, _params: ApplicationInitializationCallbackParams) -> None:
        self._bridge = _ApplicationBridge(self)

    def _launch_ui(self) -> None:
        native_window = Window()
        window = FluentWindow(
            native_window,
            title=self.title,
            width=self.width,
            height=self.height,
            min_width=self.min_width,
            min_height=self.min_height,
            theme=self.theme,
            backdrop=self.backdrop,
            custom_title_bar=self.custom_title_bar,
            brand_mark=self.brand_mark,
            center=self.center,
            on_error=self._report_error,
            on_closed=self._handle_window_closed,
        )
        self.window = window
        content = self.build(window)
        if content is not None:
            window.set_content(content)
        window.activate()
        if self._on_ready is not None:
            try:
                self._on_ready(window)
            except Exception as error:
                logger.exception("Unhandled exception in FluentApp.on_ready.")
                self._report_error(error)

    def _handle_window_closed(self) -> None:
        if self._on_closed is not None:
            try:
                self._on_closed()
            except Exception as error:
                self._report_error(error)

    def _report_error(self, error: BaseException) -> None:
        if self._on_error is not None:
            try:
                self._on_error(error)
                return
            except Exception:
                logger.exception("The FluentApp.on_error handler itself failed.")
        logger.error("PyWinUI3 application error: %s", error, exc_info=error)

    def _fail_launch(self, error: BaseException) -> None:
        self.exit_code = 1
        self._report_error(error)


__all__ = ["FluentApp"]
