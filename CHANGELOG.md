# Changelog

## 0.3.0 — 2026-12-20

### 新增

- **Tkinter 风格简化 API**：`pywinui3.simple` 提供 `Window`（别名 `Tk`）、`Label`、`Button`、`Entry`、`TextArea`、`Checkbutton`（别名 `CheckBox`）、`Scale`、`Progressbar`（别名 `ProgressBar`）、`Frame` 与 `Separator`。
- `pack()` / `grid()` 布局，`columnconfigure()` / `rowconfigure()`，`config()` / `cget()`，`get()` / `set()`，`invoke()`，`after()` / `after_cancel()`，以及 `title()` / `geometry()` / `set_theme()` 等 Tkinter 风格方法。
- 运行期间调用 `config()` 会直接更新原生控件；动态创建并 `pack()` / `grid()` 新控件会自动刷新内容，同时保留现有控件状态。
- 新示例 `examples/simple_hello.py`，以及简化 API 的纯 Python 单元测试和真实窗口集成测试。

## 0.2.0 — 2026-12-20

### 兼容性

- **支持 Python 3.16**：移除 `requires-python` 的 `<3.15` 上限，并在 `pyproject.toml` 中声明 Python 3.15 / 3.16 分类器。
- 显式依赖 `winrt-runtime>=4.2.1,<5`。Python 3.16 暂无 PyWinRT 预编译 wheel，pip 会从 `winrt-runtime` 4.2.1 源码包构建（需要 MSVC C++ 生成工具和 Windows SDK）；Python 3.11–3.15 继续使用预编译 wheel。
- 在 **Python 3.16.0a3 + Windows 11 + Windows App Runtime 2.7.2** 上验证：36 项测试全部通过，包括真实 WinUI 3 窗口、主题切换、标题栏、高 DPI、材质与定时关闭。

## 0.1.0 — 2026-12-18

首个可运行版本。作者：**Jasonmine**。0.1.0 已发布到 PyPI：<https://pypi.org/project/pywinui3/0.1.0/>。

### 新增

- `FluentApp` 与 `FluentWindow`：Windows App Runtime 引导、自定义主题标题栏、Mica / Mica Alt / Acrylic / 纯色材质、窗口尺寸与居中。
- `Theme` 运行时切换、`window.set_content()` / `build()` / `find()` 与命名作用域支持。
- 声明式组件：`ScrollPage`、`VStack`、`HStack`、`Grid`、`GridItem`、`Card`、`Section`、`PageHeader`、`Surface`、`Divider`、`Spacer`。
- 原生控件封装：`Text`、`Icon`、`Button`、`IconButton`、`ToggleSwitch`、`Slider`、`TextBox`、`ProgressBar`、`ProgressRing`、`InfoBar`、`Badge`、`NavigationView`。
- Fluent 令牌：`Typography`、`TextTone`、`SPACING`、`RADIUS`、`BRUSHES` 与 42 个 `IconName`。
- 四页组件画廊及 `pywinui3-gallery` / `python -m pywinui3.gallery` 入口。
- 四课实战教程与可运行源码：`tutorial/lesson01_hello.py` 到 `lesson04_notes.py`，最终完成一个多页笔记应用。
- 35 个纯 Python 单元测试、1 个可选真实 WinUI 3 窗口集成测试、中文 README 与实际运行截图。

### 修复

- **浅色主题系统窗口按钮对比度**：在 `AppWindowTitleBar.PreferredTheme` 中同步应用实际主题，并用 DWM 深色标志保持原生标题栏一致；修复浅色标题栏上最小化 / 最大化 / 关闭符号仍为浅色、右上角难以辨认的问题。
- **高 DPI 下界面发糊**：`FluentApp.run()` 在创建 HWND 前启用 Per-Monitor V2 DPI 感知；窗口尺寸和最小尺寸按显示器 DPI 换算为物理像素，在 125%（120 DPI）实测中保持原逻辑尺寸并清晰渲染。
