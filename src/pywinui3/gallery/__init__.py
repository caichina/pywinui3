"""The interactive PyWinUI3 component gallery."""

from __future__ import annotations

import platform
from contextlib import suppress

from winrt.microsoft.ui.xaml.controls import NavigationView as NativeNavigationView
from winrt.microsoft.ui.xaml.controls import ToggleSwitch as NativeToggleSwitch

from pywinui3 import (
    BRUSHES,
    RADIUS,
    SPACING,
    Backdrop,
    Badge,
    BadgeTone,
    Button,
    ButtonVariant,
    Card,
    Divider,
    FluentApp,
    FluentWindow,
    Grid,
    GridItem,
    HStack,
    Icon,
    IconButton,
    IconName,
    InfoBar,
    InfoBarSeverity,
    NavigationItem,
    NavigationView,
    PageHeader,
    PaneDisplayMode,
    ProgressBar,
    ProgressRing,
    ScrollPage,
    Section,
    Slider,
    Surface,
    Text,
    TextBox,
    TextTone,
    Theme,
    ToggleSwitch,
    TypeStyle,
    Typography,
    VStack,
    Widget,
    __version__,
)

_NAV_ITEMS = (
    NavigationItem(tag="overview", label="概览", icon=IconName.HOME),
    NavigationItem(tag="components", label="控件", icon=IconName.PALETTE),
    NavigationItem(tag="foundations", label="字体与令牌", icon=IconName.FONT),
    NavigationItem(tag="about", label="关于", icon=IconName.INFO),
)

_PAGES = {item.tag: item.label for item in _NAV_ITEMS}


def _swatch(label: str, brush_key: str) -> Widget:
    return VStack(
        Surface(
            height=54,
            background=brush_key,
            border_brush=BRUSHES.card_stroke,
            border_thickness=1,
            corner_radius=RADIUS.medium,
        ),
        Text(label, Typography.CAPTION, TextTone.SECONDARY),
        spacing=6,
    )


def _metric(value: str, label: str, detail: str) -> Widget:
    return Card(
        VStack(
            Text(value, Typography.TITLE, TextTone.ACCENT),
            Text(label, Typography.BODY_STRONG),
            Text(detail, Typography.CAPTION, TextTone.SECONDARY),
            spacing=2,
        ),
        padding=18,
        spacing=0,
    )


def _feature_card(icon: IconName, title: str, body: str) -> Widget:
    return Card(
        VStack(
            Surface(
                Icon(icon, size=18, tone=TextTone.ACCENT),
                width=38,
                height=38,
                horizontal_alignment="left",
                background=BRUSHES.control,
                border_brush=BRUSHES.card_stroke,
                border_thickness=1,
                corner_radius=RADIUS.medium,
            ),
            Text(title, Typography.BODY_STRONG),
            Text(body, Typography.BODY, TextTone.SECONDARY),
            spacing=8,
        ),
        padding=18,
        spacing=0,
        vertical_alignment="Stretch",
    )


def _type_row(style_name: str, size: float, sample: str, style: TypeStyle) -> Widget:
    return HStack(
        Text(f"{style_name} · {size:g}", Typography.CAPTION, TextTone.SECONDARY, width=142),
        Text(sample, style),
        spacing=18,
        vertical_alignment="center",
    )


def _about_step(number: str, title: str, body: str) -> Widget:
    return Grid(
        GridItem(Text(number, Typography.BODY_STRONG, TextTone.ACCENT, width=34)),
        GridItem(
            VStack(
                Text(title, Typography.BODY_STRONG),
                Text(body, Typography.BODY, TextTone.SECONDARY),
                spacing=2,
            ),
            column=1,
        ),
        columns=["Auto", "*"],
        column_spacing=10,
    )


def _info_row(label: str, value: str) -> Widget:
    return Grid(
        GridItem(Text(label, Typography.BODY, TextTone.SECONDARY, width=150)),
        GridItem(Text(value, Typography.BODY_STRONG), column=1),
        columns=["160", "*"],
        column_spacing=12,
    )


class GalleryApp(FluentApp):
    """The runnable gallery shipped with the package."""

    def __init__(self) -> None:
        super().__init__(
            title="PyWinUI3 Gallery",
            width=1180,
            height=760,
            min_width=940,
            min_height=620,
            theme=Theme.LIGHT,
            backdrop=Backdrop.MICA,
            brand_mark="P",
        )
        self._window: FluentWindow | None = None
        self._dark = False
        self._current_tag = "overview"

    # ------------------------------------------------------------------ shell
    def build(self, window: FluentWindow) -> Widget:
        self._window = window
        return NavigationView(
            list(_NAV_ITEMS),
            selected_tag="overview",
            on_navigate=self._on_navigate,
            content=self._page("overview"),
            pane_footer=self._pane_footer(),
            pane_title="PyWinUI3",
            open_pane_length=232,
            pane_display_mode=PaneDisplayMode.LEFT,
            is_pane_open=True,
            name="gallery_nav",
        )

    def _pane_footer(self) -> Widget:
        return VStack(
            Divider(),
            ToggleSwitch(
                "深色模式",
                is_on=self._dark,
                on_toggle=self._on_dark_toggled,
                name="theme_toggle",
            ),
            Text(f"v{__version__} · Fluent 2 · WinUI 3", Typography.CAPTION, TextTone.TERTIARY),
            spacing=10,
            padding="12,8,12,16",
        )

    def _on_navigate(self, tag: str) -> None:
        if self._window is None or tag not in _PAGES or tag == self._current_tag:
            return
        self._current_tag = tag
        nav = self._window.find("gallery_nav").as_(NativeNavigationView)
        nav.content = self._window.build(self._page(tag))

    def _go_to(self, tag: str) -> None:
        if self._window is None or tag not in _PAGES:
            return
        if tag == self._current_tag:
            return
        try:
            nav = self._window.find("gallery_nav").as_(NativeNavigationView)
            for item in nav.menu_items:
                if str(getattr(item, "tag", "")) == tag:
                    nav.selected_item = item
                    break
        except Exception:
            pass
        if tag != self._current_tag:
            self._on_navigate(tag)

    def _on_dark_toggled(self, is_on: bool) -> None:
        self._apply_dark(is_on)

    def _apply_dark(self, dark: bool) -> None:
        self._dark = bool(dark)
        if self._window is None:
            return
        self._window.set_theme(Theme.DARK if self._dark else Theme.LIGHT)
        try:
            toggle = self._window.find("theme_toggle").as_(NativeToggleSwitch)
            if bool(toggle.is_on) != self._dark:
                toggle.is_on = self._dark
        except KeyError:
            pass

    def _toggle_dark_from_button(self) -> None:
        self._apply_dark(not self._dark)
        self._action("已切换为" + ("深色主题" if self._dark else "浅色主题"))

    # ------------------------------------------------------------------ callbacks
    def _action(self, message: str) -> None:
        if self._window is None:
            return
        with suppress(KeyError):
            self._window.set_text("gallery_action_status", f"状态：{message}")

    def _on_name_changed(self, value: str) -> None:
        if self._window is None:
            return
        name = value.strip() or "访客"
        with suppress(KeyError):
            self._window.set_text("gallery_greeting", f"你好，{name}。")

    def _on_notifications_toggled(self, is_on: bool) -> None:
        if self._window is None:
            return
        with suppress(KeyError):
            self._window.set_text(
                "gallery_notify_status", "通知：已开启" if is_on else "通知：已关闭"
            )

    def _on_volume_changed(self, value: float) -> None:
        if self._window is None:
            return
        with suppress(KeyError):
            self._window.set_text("gallery_volume_status", f"音量：{round(value)}")

    # ------------------------------------------------------------------ pages
    def _page(self, tag: str) -> Widget:
        builders = {
            "overview": self._overview_page,
            "components": self._components_page,
            "foundations": self._foundations_page,
            "about": self._about_page,
        }
        return builders.get(tag, self._overview_page)()

    def _overview_page(self) -> Widget:
        swatches = [
            ("Accent 强调色", BRUSHES.accent),
            ("Layer 图层", BRUSHES.layer),
            ("Card 卡片", BRUSHES.card),
            ("Control 控件", BRUSHES.control),
            ("Success 成功", BRUSHES.success_background),
            ("Caution 警告", BRUSHES.caution_background),
            ("Critical 错误", BRUSHES.critical_background),
            ("Text 文字", BRUSHES.text_primary),
        ]
        color_grid = Grid(
            *[
                GridItem(_swatch(label, brush), row=index // 4, column=index % 4)
                for index, (label, brush) in enumerate(swatches)
            ],
            rows=["Auto", "Auto"],
            columns=["*", "*", "*", "*"],
            row_spacing=14,
            column_spacing=12,
        )
        features = Grid(
            GridItem(
                _feature_card(
                    IconName.PALETTE,
                    "原生主题令牌",
                    "文字、表面和强调色引用 WinUI ThemeResource，主题切换无需重建控件。",
                )
            ),
            GridItem(
                _feature_card(
                    IconName.CHECKMARK,
                    "真正的 WinUI 3",
                    "按钮、输入框、NavigationView 都是原生控件，自带键盘焦点、辅助功能与动效。",
                ),
                column=1,
            ),
            GridItem(
                _feature_card(
                    IconName.BRIGHTNESS,
                    "Fluent 窗口体验",
                    "Mica 材质、自定义标题栏、明暗主题与像素级 DPI 适配开箱即用。",
                ),
                column=2,
            ),
            columns=["*", "*", "*"],
            column_spacing=16,
        )
        return ScrollPage(
            PageHeader(
                "用 Python，写出原生 Fluent。",
                "PyWinUI3 将 Fluent 2 语义令牌与 WinUI 3 控件带到 Python —— 没有 WebView，也没有仿制皮肤。",
                eyebrow="FLUENT DESIGN SYSTEM · PYTHON",
            ),
            Grid(
                GridItem(_metric("18", "个 Fluent 组件", "布局、输入、导航、反馈与表面")),
                GridItem(_metric("7", "级字体阶梯", "从 Caption 到 Display"), column=1),
                GridItem(_metric("4", "种窗口材质", "Mica、Mica Alt、Acrylic 与纯色"), column=2),
                columns=["*", "*", "*"],
                column_spacing=16,
            ),
            Card(
                color_grid,
                title="一套令牌，两种主题",
                subtitle="打开侧栏的“深色模式”：卡片、文字、强调色与标题栏会一起切换。",
                spacing=18,
            ),
            Section(
                features,
                title="为 Windows 11 而设计",
                subtitle="界面由 Python 声明，由原生 WinUI 3 渲染。",
                spacing=14,
            ),
            Card(
                HStack(
                    Badge("原生控件", BadgeTone.ACCENT),
                    Badge("主题资源", BadgeTone.SUCCESS),
                    Badge("可交互", BadgeTone.NEUTRAL),
                    spacing=8,
                ),
                HStack(
                    Button(
                        "浏览控件",
                        variant=ButtonVariant.ACCENT,
                        icon=IconName.CHEVRON_RIGHT,
                        on_click=lambda: self._go_to("components"),
                    ),
                    Button(
                        "切换深色主题",
                        icon=IconName.BRIGHTNESS,
                        on_click=self._toggle_dark_from_button,
                    ),
                    spacing=10,
                ),
                Text("状态：就绪", Typography.CAPTION, TextTone.SECONDARY, name="gallery_action_status"),
                title="动手试试",
                subtitle="两个按钮都会调用真正的 WinUI 3 事件。",
                spacing=14,
            ),
            spacing=28,
            padding=32,
        )

    def _components_page(self) -> Widget:
        inputs = Grid(
            GridItem(
                VStack(
                    TextBox(
                        header="你的名字",
                        placeholder_text="输入名字…",
                        on_change=self._on_name_changed,
                        name="gallery_name",
                    ),
                    Text("你好，访客。", Typography.SUBTITLE, name="gallery_greeting"),
                    spacing=12,
                )
            ),
            GridItem(
                VStack(
                    ToggleSwitch(
                        "桌面通知",
                        is_on=False,
                        on_toggle=self._on_notifications_toggled,
                    ),
                    Text("通知：已关闭", Typography.CAPTION, TextTone.SECONDARY, name="gallery_notify_status"),
                    Slider(
                        header="音量",
                        value=42,
                        on_change=self._on_volume_changed,
                    ),
                    Text("音量：42", Typography.CAPTION, TextTone.SECONDARY, name="gallery_volume_status"),
                    spacing=8,
                ),
                column=1,
            ),
            columns=["*", "*"],
            column_spacing=28,
        )
        feedback = Grid(
            GridItem(
                Card(
                    VStack(
                        Text("同步任务", Typography.BODY_STRONG),
                        Text("64%", Typography.TITLE, TextTone.ACCENT),
                        ProgressBar(value=64, maximum=100),
                        spacing=10,
                    ),
                    spacing=0,
                    padding=18,
                )
            ),
            GridItem(
                Card(
                    VStack(
                        HStack(
                            ProgressRing(is_active=True, width=28, height=28),
                            Text("正在连接 Windows App Runtime", Typography.BODY),
                            spacing=12,
                            vertical_alignment="center",
                        ),
                        HStack(
                            Badge("成功", BadgeTone.SUCCESS),
                            Badge("警告", BadgeTone.WARNING),
                            Badge("错误", BadgeTone.CRITICAL),
                            spacing=8,
                        ),
                        spacing=14,
                    ),
                    spacing=0,
                    padding=18,
                ),
                column=1,
            ),
            columns=["*", "*"],
            column_spacing=16,
        )
        return ScrollPage(
            PageHeader(
                "控件",
                "Fluent 控件保留原生 WinUI 3 模板、键盘焦点与辅助功能语义，事件直接回到 Python 回调。",
                eyebrow="COMPONENTS",
            ),
            Card(
                HStack(
                    Button(
                        "开始构建",
                        variant=ButtonVariant.ACCENT,
                        icon=IconName.PLAY,
                        on_click=lambda: self._action("已触发主操作"),
                    ),
                    Button(
                        "查看文档",
                        icon=IconName.DOCUMENT,
                        on_click=lambda: self._action("已打开文档入口"),
                    ),
                    Button(
                        "稍后",
                        variant=ButtonVariant.SUBTLE,
                        on_click=lambda: self._action("已选择稍后"),
                    ),
                    spacing=10,
                ),
                Divider(),
                HStack(
                    IconButton(
                        IconName.SETTINGS,
                        tooltip="设置",
                        on_click=lambda: self._action("点击了设置"),
                    ),
                    IconButton(
                        IconName.SEARCH,
                        tooltip="搜索",
                        on_click=lambda: self._action("点击了搜索"),
                    ),
                    IconButton(IconName.SHARE, tooltip="分享"),
                    IconButton(IconName.DELETE, tooltip="删除", is_enabled=False),
                    Text("状态：就绪", Typography.CAPTION, TextTone.SECONDARY, name="gallery_action_status"),
                    spacing=8,
                    vertical_alignment="center",
                ),
                title="按钮",
                subtitle="强调、标准、轻量三种层级；图标按钮带有 Tooltip 与无障碍名称。",
                spacing=16,
            ),
            Card(
                inputs,
                title="输入控件",
                subtitle="输入姓名、切换通知或拖动滑块：回调直接更新 TextBlock，无需重建页面。",
                spacing=18,
            ),
            feedback,
            Card(
                VStack(
                    InfoBar(
                        "构建成功",
                        "Windows App Runtime 2.7 已就绪，所有控件均由原生 XAML 承载。",
                        severity=InfoBarSeverity.SUCCESS,
                    ),
                    InfoBar(
                        "提示",
                        "InfoBar 的颜色来自 Fluent 语义令牌，并会自动适配高对比度主题。",
                        severity=InfoBarSeverity.INFORMATIONAL,
                        is_closable=True,
                        on_close=lambda: self._action("提示条已关闭"),
                    ),
                    InfoBar(
                        "需要注意",
                        f"PyWinUI3 {__version__} 需要 Windows 11 与 Windows App Runtime 2.7。",
                        severity=InfoBarSeverity.WARNING,
                    ),
                    spacing=12,
                ),
                title="信息提示",
                subtitle="InfoBar 可关闭、可分级，并保持与主题一致。",
                spacing=16,
            ),
            spacing=24,
            padding=32,
        )

    def _foundations_page(self) -> Widget:
        type_rows: list[Widget] = []
        for style, sample in zip(
            Typography.all(),
            ("Fluent", "Fluent", "Fluent", "Fluent", "Fluent Design", "Fluent Design", "Fluent Design"),
            strict=True,
        ):
            type_rows.append(_type_row(style.name, style.size, sample, style))

        swatches = [
            ("Accent", BRUSHES.accent),
            ("Layer", BRUSHES.layer),
            ("Card", BRUSHES.card),
            ("Control", BRUSHES.control),
            ("Success", BRUSHES.success_background),
            ("Caution", BRUSHES.caution_background),
            ("Critical", BRUSHES.critical_background),
            ("Text", BRUSHES.text_primary),
        ]
        color_grid = Grid(
            *[
                GridItem(_swatch(label, brush), row=index // 4, column=index % 4)
                for index, (label, brush) in enumerate(swatches)
            ],
            rows=["Auto", "Auto"],
            columns=["*", "*", "*", "*"],
            row_spacing=14,
            column_spacing=12,
        )
        radii = HStack(
            *[
                VStack(
                    Surface(
                        width=72,
                        height=36,
                        background=BRUSHES.accent,
                        corner_radius=radius,
                    ),
                    Text(f"{label} · {radius} px", Typography.CAPTION, TextTone.SECONDARY),
                    spacing=6,
                )
                for label, radius in (
                    ("Small", RADIUS.small),
                    ("Medium", RADIUS.medium),
                    ("Large", RADIUS.large),
                )
            ],
            spacing=18,
        )
        spacing_demo = HStack(
            *[
                Surface(height=18, width=size, background=BRUSHES.accent, corner_radius=4)
                for size in (SPACING.xs, SPACING.sm, SPACING.md, SPACING.lg, SPACING.xl)
            ],
            spacing=12,
            vertical_alignment="bottom",
        )
        return ScrollPage(
            PageHeader(
                "字体与令牌",
                "Windows 11 的 Fluent 2 字体阶梯、4 的基础间距节奏和语义颜色键。",
                eyebrow="FOUNDATIONS",
            ),
            Card(
                VStack(*type_rows, spacing=12),
                title="字体阶梯",
                subtitle="Segoe UI Variable · 以设备无关像素定义 · 从 Display 到 Caption",
                spacing=18,
            ),
            Card(
                color_grid,
                title="语义颜色",
                subtitle="每个色块都引用一个 WinUI 主题资源键，切换主题时自动重算。",
                spacing=18,
            ),
            Card(
                radii,
                Divider(),
                Text("间距节奏：4 · 8 · 12 · 16 · 24", Typography.CAPTION, TextTone.SECONDARY),
                spacing_demo,
                title="形状与节奏",
                spacing=16,
            ),
            Card(
                Text("Typography.DISPLAY", Typography.BODY_STRONG, name="type_token"),
                Text(
                    "from pywinui3 import Typography, Text, Card",
                    Typography.BODY,
                    TextTone.SECONDARY,
                    FontFamily="Consolas",
                    selectable=True,
                ),
                Text(
                    "Card(Text('Hello, Fluent!', Typography.TITLE), title='原生令牌')",
                    Typography.BODY,
                    TextTone.SECONDARY,
                    FontFamily="Consolas",
                    wrap=True,
                    selectable=True,
                ),
                title="在 Python 中直接使用",
                spacing=10,
            ),
            spacing=24,
            padding=32,
        )

    def _about_page(self) -> Widget:
        python_version = platform.python_version()
        windows_version = platform.platform(terse=True)
        return ScrollPage(
            PageHeader(
                "关于 PyWinUI3",
                "一个以 Fluent Design System 为第一目标的 Python WinUI 3 库。",
                eyebrow="ABOUT",
            ),
            Card(
                VStack(
                    _about_step(
                        "01",
                        "声明式 Python 组件",
                        "Text、Card、Button、NavigationView 等组件生成结构清晰的 WinUI XAML。",
                    ),
                    Divider(),
                    _about_step(
                        "02",
                        "Fluent 2 语义令牌",
                        "布局使用 4 的基础节奏，颜色引用 WinUI ThemeResource，主题与材质自然联动。",
                    ),
                    Divider(),
                    _about_step(
                        "03",
                        "原生 WinUI 3 渲染",
                        "PyWinRT 4 投影 Microsoft.UI.Xaml，由 Windows App Runtime 在独立进程中渲染。",
                    ),
                    spacing=14,
                ),
                title="架构一览",
                spacing=16,
            ),
            Card(
                VStack(
                    _info_row("Python", python_version),
                    Divider(),
                    _info_row("版本", f"PyWinUI3 {__version__}"),
                    Divider(),
                    _info_row("UI 运行时", "WinUI 3 · Windows App SDK 2.7"),
                    Divider(),
                    _info_row("绑定", "PyWinRT 4.2 · winrt-Microsoft.WindowsAppSDK.WinUI"),
                    Divider(),
                    _info_row("系统", windows_version),
                    spacing=12,
                ),
                title="运行环境",
                spacing=16,
            ),
            Card(
                VStack(
                    Text(
                        f"{__version__} 聚焦组件、主题与窗口体验。以下能力尚未包含在这个版本中：",
                        Typography.BODY,
                        TextTone.SECONDARY,
                    ),
                    Text("• MVVM / 数据绑定与响应式状态管理", Typography.BODY, TextTone.SECONDARY),
                    Text("• 自定义控件模板与完整 Fluent 图标目录", Typography.BODY, TextTone.SECONDARY),
                    Text("• 打包（MSIX）与 Python 应用分发工具", Typography.BODY, TextTone.SECONDARY),
                    spacing=8,
                ),
                title="范围与边界",
                spacing=14,
            ),
            spacing=24,
            padding=32,
        )


def main() -> None:
    """Console entry point for ``pywinui3-gallery``."""

    raise SystemExit(GalleryApp().run())


__all__ = ["GalleryApp", "main"]
