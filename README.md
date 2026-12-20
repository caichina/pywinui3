# PyWinUI3

作者：**Jasonmine**

[![PyPI](https://img.shields.io/pypi/v/pywinui3.svg)](https://pypi.org/project/pywinui3/)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/pywinui3.svg)](https://pypi.org/project/pywinui3/)

**用 Python 写出原生的 Fluent Design System 界面。**

PyWinUI3 是一个构建在 **WinUI 3 / Windows App SDK** 之上的 Python 声明式 UI 库。它把 Fluent 2 的语义令牌、字体阶梯、控件与窗口材质带到 Python：没有 WebView，没有 HTML/CSS，也没有仿制皮肤——按钮、输入框、导航和标题栏都是真正的 Windows 原生控件。

> **喜欢 Tkinter 的写法？** 0.3.0 新增了 `pywinui3.simple`：`Window`、`Label`、`Button`、`Entry` + `pack()` / `grid()` / `config()` / `mainloop()`，底下的控件仍然是原生 WinUI 3。见下文「最简单写法：Tkinter 风格 API」和 [`examples/simple_hello.py`](examples/simple_hello.py)。

| 浅色主题 | 深色主题 |
| --- | --- |
| ![浅色主题的 PyWinUI3 画廊](docs/images/gallery-light.png) | ![深色主题的 PyWinUI3 画廊](docs/images/gallery-dark.png) |
| ![浅色主题的控件页](docs/images/components-light.png) | ![深色主题的控件页](docs/images/components-dark.png) |

## 特性

- **原生 WinUI 3**：通过 PyWinRT 4 直接投影 `Microsoft.UI.Xaml`，界面由 Windows App Runtime 2.7 渲染。
- **Fluent 语义令牌**：`BRUSHES`、`Typography` 类型阶梯与 4 的基础间距节奏；颜色引用 `ThemeResource`，切换主题时无需重建控件。
- **明暗主题与材质**：`Theme.SYSTEM / LIGHT / DARK`，`Backdrop.MICA / MICA_ALT / ACRYLIC / NONE`。
- **自定义标题栏**：自动适配明暗主题的 Fluent 标题区域；通过 `AppWindowTitleBar.PreferredTheme` 让最小化 / 最大化 / 关闭符号在浅色模式下反色为深色，在深色模式下使用浅色。
- **高 DPI 清晰渲染**：启动时启用 Per-Monitor V2 DPI 感知，并把逻辑尺寸换算成显示器的实际像素，避免在 125% / 150% 缩放下被系统位图拉伸。
- **Python 事件回调**：点击、切换、输入、滑块、导航与 InfoBar 关闭都直接回调到 Python。
- **Tkinter 风格简化 API**：`pywinui3.simple` 让你创建窗口、创建带父级的控件、`pack()` / `grid()`、`config()` 和 `mainloop()`，代码比声明式组件树更短。
- **完整画廊**：`examples/gallery.py` 展示概览、控件、字体与令牌、关于四个页面，可实时切换主题。
- **可测试的声明式组件**：组件树在纯 Python 中生成 XAML；无色、无窗口环境下也能进行单元测试。

## 环境要求

| 项目 | 要求 |
| --- | --- |
| 操作系统 | Windows 11（x64 已验证；Windows 10 未测试） |
| Python | CPython 3.11 – 3.16（3.16 目前为 alpha） |
| 运行时 | Windows App Runtime **2.7**（Windows App SDK 2.7.x） |
| 绑定 | PyWinRT 4.2 / `winrt-Microsoft.WindowsAppSDK.WinUI` 2.7.x |

> Windows App Runtime 需要单独安装：<https://learn.microsoft.com/windows/apps/windows-app-sdk/downloads>。
> 如果缺少匹配的运行时，`FluentApp.run()` 使用 `ON_NO_MATCH_SHOW_UI` 启动选项，让 Windows App SDK 提示安装。

本项目在 **Windows 11 26200、Windows App Runtime 2.7.2** 上完成过真实窗口验证，覆盖 **Python 3.13.0** 与 **Python 3.16.0a3**。在 Python 3.16 上 36 项测试全部通过。

## 安装

已发布到 PyPI：[pywinui3 0.3.0](https://pypi.org/project/pywinui3/)。

```powershell
python -m pip install pywinui3
```

> **Python 3.16 注意**：PyWinRT 目前还没有发布 `winrt-runtime` 的 cp316 预编译 wheel，pip 会自动从源码包构建它。请先安装 Visual Studio 的“使用 C++ 的桌面开发”工作负载和 Windows SDK。Python 3.11–3.15 可直接使用预编译 wheel；Python 3.16 目前仍是 alpha 版本。

也可以指定国内镜像源（镜像站会从 PyPI 自动同步，若尚未同步可换用其他源或官方源）：

```powershell
# 清华 TUNA
python -m pip install pywinui3 -i https://pypi.tuna.tsinghua.edu.cn/simple
# 腾讯云
python -m pip install pywinui3 -i https://mirrors.cloud.tencent.com/pypi/simple
# 华为云
python -m pip install pywinui3 -i https://repo.huaweicloud.com/repository/pypi/simple
# 上海交通大学
python -m pip install pywinui3 -i https://mirror.sjtu.edu.cn/pypi/web/simple
```

`python` 需要指向 Python 3.11 或更高版本。安装后即可运行示例：

```powershell
python -m pywinui3.gallery
# 或者（项目虚拟环境中）
.\.venv\Scripts\python.exe examples\gallery.py
```

安装后还提供了 `pywinui3-gallery` 控制台入口。

从源码开发安装（需要修改库代码时）：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

## 最简单写法：Tkinter 风格 API

如果你习惯 Tkinter，可以直接用 `pywinui3.simple`，不用手写组件树，也不用继承 `FluentApp`：

```python
from pywinui3.simple import Button, Entry, Label, Window

win = Window("Hello", width=620, height=460, theme="light")

Label(win, "Hello, PyWinUI3!", style="title").pack(pady=(0, 12))
name = Entry(win, placeholder="输入名字").pack(fill="x")
message = Label(win, "你好，世界！", style="subtitle").pack(fill="x", pady=(16, 8))


def greet() -> None:
    message.config(text=f"你好，{name.get()}！")


Button(win, "打个招呼", command=greet, accent=True).pack(pady=(8, 0))
win.mainloop()
```

完整可运行版本见 [`examples/simple_hello.py`](examples/simple_hello.py)：

```powershell
.\.venv\Scripts\python.exe examples\simple_hello.py
```

![Tkinter 风格简化 API 的运行截图](docs/images/simple-hello.png)

操作方式与 Tkinter 很接近：

- 第一个参数是父容器（`Window` 或 `Frame`），例如 `Label(win, "你好")`、`Button(win, "确定", command=ok)`。
- 用 `.pack(...)` 或 `.grid(...)` 放入窗口；同一个父容器里不要混用两种方式。
- 用 `.config(...)` 修改文字、状态、占位提示等，用 `.cget(...)` 读取；`Entry` / `TextArea` 还支持 `.get()`、`.set()`、`.insert()`、`.delete()`、`.clear()`。
- 用 `.mainloop()` 启动窗口；`win.title("新标题")`、`win.geometry("800x600")`、`win.set_theme("dark")`、`win.after(500, callback)` 也可用。

| 控件 | 说明 |
| --- | --- |
| `Window(title, width=760, height=560, theme="system", backdrop="mica")`（别名 `Tk`） | 顶层窗口；`title()`、`geometry()`、`set_theme()`、`set_backdrop()`、`after()` / `after_cancel()`、`destroy()` |
| `Label(win, text, style="body", size=None, bold=None, color="primary")` | 文本；`style` 可取 `display`、`title_large`、`title`、`subtitle`、`body_strong`、`body`、`caption` |
| `Button(win, text, command=..., accent=True, flat=False, state="normal")` | `invoke()`；`config(text=..., state="disabled")` |
| `Entry(win, placeholder=..., text="", width=300, on_change=...)` | `get()` / `set()` / `insert()` / `delete()` / `clear()`；`state` 可取 `normal`、`readonly`、`disabled` |
| `TextArea(win, placeholder=..., height=5, on_change=...)` | 多行输入框，API 与 `Entry` 相同 |
| `Checkbutton(win, text, checked=False, command=...)`（别名 `CheckBox`） | `get()` / `set()` / `toggle()` / `invoke()` |
| `Scale(win, from_=0, to=100, value=..., step=1, command=...)` | 水平滑块；`get()` / `set()`；`command` 接收新的 `float` 值 |
| `Progressbar(win, value=0, maximum=100)`（别名 `ProgressBar`） | `get()` / `set()`；`config(value=..., maximum=...)` |
| `Frame(win, title=..., border=True, padding=16, spacing=10)` | 容器；内部控件同样使用 `pack()` / `grid()`；`clear()` 清空子控件 |
| `Separator(win)` | 水平分隔线 |

布局：

```python
# 垂直堆叠；side="left" 让连续的控件排成一行
Entry(win, placeholder="名字").pack(fill="x", pady=4)
Button(win, "确定").pack(side="left", padx=4)

# 表单网格；columnconfigure(0, weight=1) 让第 0 列拉伸
win.columnconfigure(0, weight=1)
Label(win, "邮箱").grid(row=0, column=0, sticky="w")
Entry(win, placeholder="name@example.com").grid(row=1, column=0, sticky="we", pady=6)
```

`pack` 支持 `side="top" | "left"`、`fill="none" | "x" | "y" | "both"`、`padx` / `pady`；`grid` 支持 `row`、`column`、`rowspan`、`columnspan`、`sticky="nsew"`、`padx` / `pady`。运行期间 `config()` 会直接更新原生控件；新建控件并调用 `pack()` / `grid()` 会自动刷新界面，同时保留已有控件的状态。`Frame` 可以嵌套，用来组合行、列或卡片。

这是面向简单界面的 Tkinter 风格子集，不是 Tkinter 的替代实现：没有 `StringVar`、`place()`、`side="right" | "bottom"` 或任意 Tk 颜色名；颜色使用 Fluent 语义色（如 `primary`、`secondary`、`accent`、`success`、`critical`）。完整声明式能力仍然保留在下面的 API 中。

## 快速开始

```python
from pywinui3 import (
    Backdrop,
    Button,
    ButtonVariant,
    Card,
    FluentApp,
    HStack,
    IconName,
    ScrollPage,
    Text,
    TextTone,
    Theme,
    Typography,
    VStack,
)


def greet(window) -> None:
    window.set_text("status", "你好，Fluent！按钮回调已在 Python 中执行。")


app = FluentApp(
    title="Hello, Fluent",
    width=860,
    height=600,
    theme=Theme.LIGHT,
    backdrop=Backdrop.MICA,
    content=ScrollPage(
        Text("Hello, Fluent.", Typography.TITLE_LARGE),
        Text(
            "这是一个原生 WinUI 3 窗口，由 Python 声明并渲染。",
            Typography.SUBTITLE,
            TextTone.SECONDARY,
        ),
        Card(
            VStack(
                Text("第一张卡片", Typography.SUBTITLE),
                Text(
                    "卡片、文字和标题栏都会跟随 Fluent 主题。",
                    Typography.BODY,
                    TextTone.SECONDARY,
                ),
                HStack(
                    Button(
                        "打个招呼",
                        variant=ButtonVariant.ACCENT,
                        icon=IconName.MESSAGE,
                        on_click=lambda: greet(app.window),
                    ),
                    Button("退出", variant=ButtonVariant.SUBTLE, on_click=lambda: app.window.close()),
                    spacing=10,
                ),
                Text("状态：等待点击", Typography.CAPTION, TextTone.SECONDARY, name="status"),
                spacing=14,
            ),
            title="PyWinUI3 示例",
            spacing=18,
        ),
        spacing=22,
        padding=36,
    ),
)

if __name__ == "__main__":
    raise SystemExit(app.run())
```

完整可运行版本见 [`examples/hello.py`](examples/hello.py)。

## 实战教程

想系统学习这个库，可以从 [`tutorial/README.md`](tutorial/README.md) 开始：四课带你从第一个计数器窗口写到多页笔记应用。

| 课 | 运行命令（项目虚拟环境） | 内容 |
| --- | --- | --- |
| 01 | `.\.venv\Scripts\python.exe tutorial\lesson01_hello.py` | 第一个窗口与按钮回调 |
| 02 | `.\.venv\Scripts\python.exe tutorial\lesson02_layout.py` | VStack / HStack / Grid / Card 布局 |
| 03 | `.\.venv\Scripts\python.exe tutorial\lesson03_state.py` | 状态驱动的待办清单 |
| 04 | `.\.venv\Scripts\python.exe tutorial\lesson04_notes.py` | 多页笔记应用与主题切换 |

## 声明式组件

所有组件都是普通的 Python 对象，可以自由组合。组件返回一个 XAML 片段，同时登记需要绑定的 Python 回调。

### 布局与表面

| 组件 | 说明 |
| --- | --- |
| `ScrollPage(*children, padding=32, spacing=24, max_width=None)` | 垂直滚动页面；设置 `max_width` 后内容水平居中 |
| `VStack(*children, spacing=12)` / `HStack(*children, spacing=8)` | 一维堆叠布局 |
| `Grid(*children, rows=None, columns=None, spacing=None)` + `GridItem(child, row=0, column=0, row_span=1, column_span=1)` | 二维网格布局；带星号、`Auto` 或固定大小的轨道 |
| `Card(*children, title=None, subtitle=None, padding=20, corner_radius=8)` | 使用 Fluent 卡片背景、描边与圆角的表面 |
| `Section(*children, title=None, subtitle=None)` | 带标题的内容分组（无卡片背景） |
| `PageHeader(title, description=None, eyebrow=None, actions=None)` | 页面标题区，可放操作按钮 |
| `Surface(child=None, background=None, border_brush=None, corner_radius=8, padding=None)` | 自定义圆角表面；颜色参数传入 `...Brush` 主题键即可自动适配主题 |
| `Divider()` / `Spacer(height=8)` | 分隔线与固定间隔 |

### 文本与图标

| 组件 | 说明 |
| --- | --- |
| `Text(text, style=Typography.BODY, tone=TextTone.PRIMARY, wrap=True, max_lines=None, selectable=False)` | 使用 Fluent 字体阶梯的文本块 |
| `Typography.DISPLAY / TITLE_LARGE / TITLE / SUBTITLE / BODY_STRONG / BODY / CAPTION` | 7 级 Windows 11 字体阶梯 |
| `TextTone.PRIMARY / SECONDARY / TERTIARY / DISABLED / ACCENT / SUCCESS / WARNING / CRITICAL / ON_ACCENT` | 语义前景色；也可传 `"secondary"` 等小写名称 |
| `Icon(name, size=16, tone=TextTone.PRIMARY)` | Segoe Fluent Icons 图标 |
| `IconName.HOME / SETTINGS / PALETTE / FONT / INFO / PLAY / DOCUMENT / BRIGHTNESS / …` | 内置 42 个常用图标；也可直接传一个字体字形字符串 |

### 控件

| 组件 | 说明 |
| --- | --- |
| `Button(text, variant=ButtonVariant.STANDARD, icon=None, on_click=None)` | `STANDARD`、`ACCENT`、`SUBTLE` 三种按钮 |
| `IconButton(icon, tooltip=None, on_click=None)` | 36×36 的图标按钮，自动生成 Tooltip 与无障碍名称 |
| `ToggleSwitch(header=None, is_on=False, on_toggle=None)` | 开关；`on_toggle(is_on: bool)` |
| `Slider(minimum=0, maximum=100, value=0, step_frequency=1, header=None, on_change=None)` | 滑块；`on_change(value: float)` |
| `TextBox(text="", placeholder_text="", header=None, on_change=None, multiline=False, is_read_only=False)` | 文本框；`on_change(value: str)` |
| `ProgressBar(value=0, maximum=100, is_indeterminate=False)` | 线性进度条 |
| `ProgressRing(is_active=True, width=32, height=32)` | 环形进度指示器 |
| `InfoBar(title, message, severity=InfoBarSeverity.INFORMATIONAL, is_closable=False, on_close=None)` | 行内消息条；严重级别支持 `success` 等小写名称 |
| `Badge(text, tone=BadgeTone.NEUTRAL)` | 胶囊徽章；`NEUTRAL / ACCENT / SUCCESS / WARNING / CRITICAL` |

### 导航

```python
from pywinui3 import IconName, NavigationItem, NavigationView, PaneDisplayMode

nav = NavigationView(
    [
        NavigationItem(tag="home", label="首页", icon=IconName.HOME),
        NavigationItem(tag="settings", label="设置", icon=IconName.SETTINGS),
    ],
    selected_tag="home",
    on_navigate=lambda tag: print("selected", tag),
    pane_title="My App",
    pane_display_mode=PaneDisplayMode.AUTO,
)
```

`NavigationView` 还可接收 `content=Widget`、`pane_footer=Widget`、`header`、`is_settings_visible` 与 `is_pane_open`。`on_navigate(tag)` 接收的是 `NavigationItem.tag` 对应的字符串。

## 窗口、主题与材质

`FluentApp` 会在启动时创建 `FluentWindow`，并把它传给 `build(window)` 与 `on_ready(window)`：

```python
from pywinui3 import Backdrop, FluentApp, FluentWindow, ScrollPage, Text, Theme, Typography


class NotesApp(FluentApp):
    def __init__(self) -> None:
        super().__init__(title="Notes", width=1040, height=700, theme=Theme.SYSTEM)

    def build(self, window: FluentWindow):
        return ScrollPage(Text("我的笔记", Typography.TITLE_LARGE))

    def on_ready(self, window: FluentWindow) -> None:
        window.set_theme(Theme.DARK)          # 或 Theme.SYSTEM / Theme.LIGHT
        window.set_backdrop(Backdrop.MICA_ALT)  # MICA / MICA_ALT / ACRYLIC / NONE
        window.title = "Notes · 已就绪"


if __name__ == "__main__":
    raise SystemExit(NotesApp().run())
```

`FluentWindow` 的常用 API：

| API | 说明 |
| --- | --- |
| `window.title = "..."` | 同时更新原生窗口标题与自定义标题栏文本 |
| `window.theme` / `window.actual_theme` | 请求的主题 / 当前生效的浅色或深色主题 |
| `window.set_theme(Theme.DARK)` | 切换根元素主题；标题栏、MICA 与全部 `ThemeResource` 一起更新 |
| `window.set_backdrop(Backdrop.MICA_ALT)` | 切换窗口背后材质；不可用时回退到纯色 Fluent 表面，`window.backdrop` 返回实际值 |
| `window.set_content(widget_or_xaml)` | 替换标题栏下方的整个页面，并重新绑定回调 |
| `window.build(widget_or_xaml)` | 生成一个已绑定事件的独立 `UIElement`，适合赋给 `NavigationView.content` 等容器 |
| `window.find(name)` | 查找当前页面或最近构建片段中的命名控件，返回原生 WinRT 对象 |
| `window.set_text(name, value)` | 更新命名 `TextBlock` 的便捷方法 |
| `window.activate()` / `window.close()` | 激活或关闭窗口 |
| `window.native` / `window.app_window` | 需要高级 WinUI 能力时直接访问底层对象 |

> `window.find(name)` 返回的是原生控件。例如 `window.find("headline").as_(TextBlock).text = "..."`。从 PyWinRT 导入原生类型时使用 `from winrt.microsoft.ui.xaml.controls import TextBlock`。

### 动态页面与名称作用域

`window.build(...)` 生成的片段拥有独立的 XAML 名称作用域。`FluentWindow.find()` 会优先在当前片段中查找，因此下面这种常见的导航写法可以正常工作：

```python
from winrt.microsoft.ui.xaml.controls import NavigationView as NativeNavigationView


def make_navigation_handler(window):
    def on_navigate(tag: str) -> None:
        nav = window.find("main_nav").as_(NativeNavigationView)
        nav.content = window.build(build_page(tag))

    return on_navigate
```

片段从视觉树卸载后会自动从查找范围中移除。替换整个窗口内容（`set_content`）时，旧页面的回调订阅也会被清理。

### 事件回调的错误处理

回调在 UI 线程同步调用。默认情况下，回调抛出的异常会记录到 `pywinui3` logger，应用不会崩溃。可以传入自己的错误处理器：

```python
import traceback

app = FluentApp(
    content=page,
    on_error=lambda error: traceback.print_exception(error),
)
```

`on_ready` 在窗口激活后调用；`on_closed` 在窗口关闭时调用。

## 自定义 XAML 扩展

每个组件都接受额外的 XAML 属性作为关键字参数。例如给 `Text` 设置等宽字体：

```python
Text("print('hello')", Typography.BODY, FontFamily="Consolas", selectable=True)
```

`Raw(xaml)` 可以嵌入手写 XAML 片段。`Binding(name, EventKind.CLICK, callback)` 可为手写片段中的命名控件登记事件。这条路径面向了解 WinUI XAML 的高级使用者。

## 项目结构

```text
pywinui3/
├─ src/pywinui3/
│  ├─ app.py          # FluentApp：WinRT Application 引导、窗口生命周期
│  ├─ window.py       # FluentWindow：标题栏、主题、材质、事件桥接、命名作用域
│  ├─ components.py   # 声明式 Fluent 组件
│  ├─ simple.py       # Tkinter 风格简化 API（0.3.0 新增）
│  ├─ tokens.py       # Fluent 颜色 / 间距 / 圆角 / 字体令牌
│  ├─ icons.py        # Segoe Fluent Icons 字形
│  ├─ theme.py        # Theme / Backdrop 枚举
│  ├─ _win32.py       # Per-Monitor DPI 感知、逻辑像素换算与窗口按钮主题
│  └─ gallery/        # 画廊应用
├─ examples/          # hello.py、simple_hello.py、gallery.py
├─ tutorial/          # 四课实战教程与可直接运行的源码
├─ tests/             # 50 个纯 Python 单元测试 + 2 个可选真实窗口测试
├─ docs/images/       # 实际运行截图
└─ pyproject.toml
```

## 开发与测试

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check src tests examples tutorial
.\.venv\Scripts\python.exe -m build
```

真实 WinUI 3 窗口测试默认跳过（它会在桌面上短暂打开一个原生窗口），需要显式开启：

```powershell
$env:PYWINUI3_RUN_WINUI_TESTS = "1"
.\.venv\Scripts\python.exe -m pytest tests\test_winui_integration.py tests\test_simple_integration.py -q
```

测试覆盖组件 XAML/绑定生成、令牌与图标、画廊页面、`FluentApp` 配置、DPI 像素换算、简化 API 的布局与状态更新，以及真实 WinUI 窗口的 DPI 感知、窗口物理尺寸、标题栏明暗状态、主题切换、材质切换、文本更新、动态控件和定时关闭。

## 设计边界与路线图

0.3.0 是一个**扎实的 alpha 起点**，不是 Fluent Design System 的完整实现：

- 还没有 MVVM / 响应式状态管理；声明式 API 用 `window.find()`、`set_text()` 或重建页面完成动态更新，简化 API 用 `config()` / `set()` 或自动刷新处理。
- `pywinui3.simple` 是 Tkinter 风格的实用子集，不是完整的 Tkinter 兼容层；它目前只支持水平 `Scale`、`pack(side="top" | "left")`，且每个容器只能用一种布局管理器。
- 没有自定义控件模板 API；组件通过常用属性生成原生 Fluent 控件，额外 XAML 属性可作为扩展入口。
- 仅实现一个窗口；多窗口、对话框与画中画尚未封装。
- 内置图标是精选集合（42 个），不是完整的 Segoe Fluent Icons 目录；可传任意字形字符串。
- 已适配高 DPI 与窗口大小变化；在 `PaneDisplayMode.AUTO` 下，窄窗口的 `NavigationView` 会自动切换为顶部或紧凑布局。
- 未提供 MSIX 打包、安装器或冻结成单个 exe 的流程；请使用 Python 环境分发。
- 已在 Windows 11 x64 + Windows App Runtime 2.7.2 上，用 Python 3.13.0 与 Python 3.16.0a3 完成真实窗口与全量测试验证；其他组合需要自行验证。

后续方向：响应式状态与数据绑定、`ListView` 数据模板、更多 Fluent 控件（ComboBox、MenuFlyout、ContentDialog、TabView）、多窗口、资源字典主题定制，以及打包工具。

## 许可证

[MIT](LICENSE)
