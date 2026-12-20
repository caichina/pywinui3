# 用 Python 写原生 WinUI 3 界面：我开源了 Fluent Design System 库 PyWinUI3

大家好，我是 **Jasonmine**。

用 Python 做 Windows 桌面工具时，经常会遇到一个取舍：

- Tkinter 简单，但界面不够现代；
- PySide / PyQt 功能强大，但控件和 Fluent Design 是另一套视觉体系；
- 用 WebView 套前端，又要维护 Python + HTML/CSS/JS 两套技术栈。

如果希望界面是真正的 Windows 11 原生控件，支持 Mica、浅色/深色主题和系统高 DPI，同时继续用 Python 写界面声明与事件逻辑，可以试试我最近开源的 **PyWinUI3**。

项目地址：

- GitHub：<https://github.com/caichina/pywinui3>
- PyPI：<https://pypi.org/project/pywinui3/0.2.0/>

> 【图片位置 1：在 CSDN 编辑器中上传 `docs/images/gallery-light.png`】
>
> 【图片位置 2：上传 `docs/images/gallery-dark.png`】

## PyWinUI3 是什么

一句话：**用 Python 声明组件树，由原生 WinUI 3 渲染，而不是用 Web 技术仿制 Fluent 外观。**

```text
Python 状态 / 事件回调
        │
        ▼
Python 组件树（Text、Card、Button、NavigationView……）
        │
        ▼
WinUI XAML → PyWinRT → Microsoft.UI.Xaml 原生控件
```

它把 Fluent 2 的语义颜色、字体阶梯、间距、圆角封装成 Python 组件和令牌：

- 文字、卡片、背景使用 `ThemeResource`，切换明暗主题时自动更新；
- 窗口可以使用 Mica、Mica Alt、Acrylic 或纯色材质；
- 按钮、输入框、滑块、NavigationView 等由 Windows App SDK 渲染；
- 点击、文本变化、开关、滑块、导航都有对应的 Python 回调；
- 标题栏按钮会跟随应用实际主题切换深色/浅色符号；
- 启动时启用 Per-Monitor V2 DPI 感知，在 125% / 150% 缩放下保持清晰。

当前版本 `0.2.0` 包含 18 个 Fluent 组件、7 级字体阶梯、42 个内置图标和四页可交互画廊，并已支持 Python 3.16。

## 安装

环境要求：

- Windows 11（x64）
- Python 3.11 – 3.16（3.16 目前为 alpha）
- Windows App Runtime 2.7（Windows App SDK 2.7.x）

> Python 3.16 用户注意：PyWinRT 暂时还没有 cp316 的预编译 wheel，pip 会自动从源码构建 `winrt-runtime`，需要本机安装 Visual Studio 的“使用 C++ 的桌面开发”工作负载和 Windows SDK。

```powershell
python -m pip install pywinui3
```

也可以使用国内镜像源：

```powershell
# 华为云
python -m pip install pywinui3 -i https://repo.huaweicloud.com/repository/pypi/simple

# 上海交通大学
python -m pip install pywinui3 -i https://mirror.sjtu.edu.cn/pypi/web/simple

# 清华 TUNA
python -m pip install pywinui3 -i https://pypi.tuna.tsinghua.edu.cn/simple
```

国内镜像会从 PyPI 自动同步，如果某个源暂时没有最新版本，可以换用其他源或官方 PyPI。

Windows App Runtime 下载入口：

<https://learn.microsoft.com/windows/apps/windows-app-sdk/downloads>

## 写一个最小窗口

保存为 `hello.py` 并运行：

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
                    "卡片、文字与标题栏都会跟随 Fluent 主题。",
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
                    Button(
                        "退出",
                        variant=ButtonVariant.SUBTLE,
                        on_click=lambda: app.window.close(),
                    ),
                    spacing=10,
                ),
                Text(
                    "状态：等待点击",
                    Typography.CAPTION,
                    TextTone.SECONDARY,
                    name="status",
                ),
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

运行：

```powershell
python hello.py
```

你会得到一个带 Mica 材质的 WinUI 3 窗口。点击“打个招呼”，`greet()` 会通过 `window.set_text()` 更新命名为 `status` 的文本块。

## 怎么写出可维护的小应用

`0.2.0` 还没有 MVVM 或响应式状态库，但可以先用一个非常清晰的模式：

```python
def add_task(self) -> None:
    text = self.draft.strip()
    if not text:
        return
    self.tasks.append((text, False))
    self.draft = ""
    self.refresh()

def refresh(self) -> None:
    self.window.set_content(self.view())
```

也就是：**状态改变后，把界面当作状态的函数重新生成**。`FluentWindow` 会为新组件树重新绑定事件回调。

多页面场景则用 `NavigationView`：

```python
NavigationView(
    [
        NavigationItem(tag="notes", label="笔记", icon=IconName.DOCUMENT),
        NavigationItem(tag="summary", label="统计", icon=IconName.PALETTE),
    ],
    selected_tag=self.current_page,
    on_navigate=self.navigate,
    content=self.page(self.current_page),
    name="notes_nav",
)
```

页面切换时，`window.build(page)` 会加载新页面的 XAML、记住独立的名称作用域，并绑定新页面上的事件。

> 【图片位置 3：上传 `docs/images/components-light.png`】

## 两个实际踩过的坑

### 1. 浅色标题栏上的窗口按钮仍是白色

使用自定义标题栏后，WinUI 的原生最小化 / 最大化 / 关闭按钮并不会自动跟应用的主题反色。当系统是深色、应用设置为浅色时，右上角符号会变成白色，几乎看不清。

解决方法是通过 `AppWindowTitleBar.PreferredTheme` 明确告诉系统标题栏使用 `Light` 或 `Dark`，并在应用主题变化时重新同步：

```python
app_window.title_bar.preferred_theme = (
    TitleBarTheme.DARK if dark else TitleBarTheme.LIGHT
)
```

PyWinUI3 把这个同步过程封装在 `FluentWindow.set_theme()` 里。

### 2. Python + WinUI 在高 DPI 下模糊

普通 Python 进程默认是 DPI Unaware。Windows 会在 125% / 150% 显示缩放下把整个窗口当位图拉伸，于是界面看起来发虚。

在创建任何 HWND 之前调用：

```python
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
```

其中 `-4` 代表 `PER_MONITOR_AWARE_V2`。随后用显示器实际 DPI 换算 `AppWindow` 的尺寸，例如在 125%（120 DPI）下把逻辑尺寸 `1180×760` 转换为 `1475×950`。这样 XAML 会直接按物理像素渲染，文字就清晰了。

这两项修复也写进了真实窗口集成测试里。

## 教程与示例

项目附带了四课实战教程，从计数器一路做到多页笔记应用：

1. 第一个窗口与按钮回调
2. `VStack` / `HStack` / `Grid` / `Card` 布局
3. 状态驱动的待办清单
4. `NavigationView` 多页笔记应用与主题切换

教程入口：

<https://github.com/caichina/pywinui3/tree/main/tutorial>

完整画廊：

```powershell
python -m pywinui3.gallery
```

或直接运行源码：

<https://github.com/caichina/pywinui3/blob/main/examples/gallery.py>

> 【图片位置 4：上传 `docs/images/components-dark.png`】

## 当前边界

`0.2.0` 是一个 alpha 版本，我想如实说明它的范围：

- 仅支持 Windows；没有跨平台计划；
- 还没有 MVVM / 响应式数据绑定，动态界面通过 `window.find()`、`set_text()` 或重建组件树完成；
- 只实现了常用组件子集，不是整个 Fluent Design System 的完整复刻；
- 单窗口；尚未封装多窗口、对话框和 MSIX 打包；
- 已在 Windows 11 x64 + Python 3.13 / Python 3.16.0a3 + Windows App Runtime 2.7.2 上完整验证。

后续会继续补充更多控件、状态管理和打包工具。欢迎 Star、提 Issue 或 PR，也欢迎告诉我你最想先看到哪个组件。

## 项目地址

- GitHub：<https://github.com/caichina/pywinui3>
- PyPI：<https://pypi.org/project/pywinui3/>
- Releases：<https://github.com/caichina/pywinui3/releases/tag/v0.2.0>
- 教程：<https://github.com/caichina/pywinui3/tree/main/tutorial>

如果这个项目对你有帮助，欢迎点一个 Star。感谢阅读！
