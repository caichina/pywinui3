# PyWinUI3 实战入门

从第一个窗口开始，四课做成一个 **PyNotes 多页笔记应用**。

每一课都是一个可以独立运行的脚本，建议顺序是：**先运行看效果 → 再读代码 → 改一处并重新运行 → 做课后练习**。

## 运行方式

在项目根目录执行。项目虚拟环境：

```powershell
.\.venv\Scripts\python.exe tutorial\lesson01_hello.py
```

也可以用已经安装 PyWinUI3 的 Python 3.11–3.14（确保 `python` 指向它）：

```powershell
python tutorial\lesson01_hello.py
```

> 运行前请先关闭旧的示例窗口，避免同时出现多个同名窗口。

## 课程路线

| 课 | 文件 | 你会学到 | 运行后会看到 |
| --- | --- | --- | --- |
| 01 | [lesson01_hello.py](lesson01_hello.py) | `FluentApp`、`build(window)`、组件树、按钮回调、`window.set_text()` | 一个能加一、能清零的计数器 |
| 02 | [lesson02_layout.py](lesson02_layout.py) | `ScrollPage`、`PageHeader`、`VStack`、`HStack`、`Grid`、`Card`、`Badge`、`ProgressBar` | 一张静态的“今日习惯”仪表盘 |
| 03 | [lesson03_state.py](lesson03_state.py) | 状态驱动界面、`TextBox.on_change`、闭包捕获下标、`window.set_content()` 重建页面 | 能添加、完成、删除任务的待办清单 |
| 04 | [lesson04_notes.py](lesson04_notes.py) | `NavigationView`、多页面、`window.build()`、共享状态、主题切换 | 一个可添加 / 删除笔记的多页应用 |

## 先记住这张图

```text
Python 状态 (self.tasks / self.notes)
        │
        │  view() / page() 生成组件树
        ▼
Widget 树（VStack、Card、Button、TextBox……）
        │
        │  FluentApp 交给 FluentWindow 加载
        ▼
真正的 WinUI 3 控件（带键盘焦点、无障碍与 Fluent 样式）
        │
        │  用户点击 / 输入 / 切换
        ▼
Python 回调（on_click / on_change / on_toggle）
        │
        └── 修改状态 → 更新控件或重新生成组件树
```

所有组件都是普通的 Python 对象；`FluentApp.run()` 负责启动 Windows App Runtime 和 WinUI 消息循环。

## 第 1 课：先让窗口出现

这一课最重要的三个名字：

- `FluentApp`：应用入口。构造参数描述窗口标题、尺寸、主题与 Mica 材质。
- `build(self, window)`：返回初始界面。它是一个组件树，不是字符串模板。
- `name="counter"` + `window.set_text("counter", "1")`：给控件起名，之后可以直接更新它。

```python
class CounterApp(FluentApp):
    def __init__(self) -> None:
        super().__init__(title="计数器", width=820, height=600)
        self.count = 0

    def build(self, window):
        self.window = window
        return ScrollPage(
            Text(str(self.count), Typography.DISPLAY, name="counter"),
            Button("+1", on_click=self.increment),
        )

    def increment(self) -> None:
        self.count += 1
        self.window.set_text("counter", str(self.count))
```

**课后练习**：把标题改掉、给按钮换一个 `IconName`，再加一个“减一”按钮，并在数字为 0 时不减少。

## 第 2 课：布局就是嵌套

先选“在一行还是一列”：`HStack` / `VStack`；需要对齐成表格时用 `Grid`：

```python
Grid(
    GridItem(左列控件),
    GridItem(中列控件, column=1),
    GridItem(右列控件, column=2),
    columns=["Auto", "*", "Auto"],  # Auto 包住内容，* 分剩余空间
    column_spacing=12,
)
```

布局小抄：

| 你想要的 | 用什么 |
| --- | --- |
| 一列控件，间距 16 | `VStack(a, b, c, spacing=16)` |
| 一行按钮 | `HStack(btn1, btn2, spacing=10)` |
| 三等分指标卡 | `Grid(..., columns=["*", "*", "*"])` |
| 卡片 | `Card(内容, title="标题")` |
| 整页滚动 | `ScrollPage(..., padding=32, spacing=24)` |
| 左右两端对齐 | 用 `Grid` 的 `["Auto", "*", "Auto"]` 三列，而不是手动加很多空格 |

**课后练习**：把 `lesson02_layout.py` 里 `columns=["2*", "*"]` 改成 `["*", "*"]`，再加一个习惯行，比较左右两栏宽度。

## 第 3 课：状态驱动界面

这一课用最简单也最可靠的小应用模式：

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

**状态改变后，把整个界面当作状态的纯函数重新生成。** 新界面上的按钮会由 `FluentWindow` 自动重新绑定回调。

两个容易踩的点：

1. **不同控件的回调参数不同**：

   | 组件 | 回调 | 参数 |
   | --- | --- | --- |
   | `Button` | `on_click` | 无 |
   | `TextBox` | `on_change` | 当前文本 `str` |
   | `Slider` | `on_change` | 当前数值 `float` |
   | `ToggleSwitch` | `on_toggle` | 当前开关 `bool` |
   | `NavigationView` | `on_navigate` | `NavigationItem.tag` |

2. **循环里创建回调要用默认参数保存当前下标**：

   ```python
   on_click=lambda index=index: self.delete_task(index)  # 正确
   on_click=lambda: self.delete_task(index)              # 错误：之后 index 都变成最后一个
   ```

**课后练习**：给 `lesson03_state.py` 增加一个“全部完成”按钮：

```python
Button("全部完成", on_click=self.complete_all)

def complete_all(self) -> None:
    self.tasks = [(text, True) for text, _ in self.tasks]
    self.refresh()
```

## 第 4 课：多页面与主题

`NavigationView` 负责左侧导航栏；当前页面的内容可以交给它：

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

切换页面时只替换内容区：

```python
nav = self.window.find("notes_nav").as_(NativeNavigationView)
nav.content = self.window.build(self.page(tag))
```

- `self.window.build(page)`：生成并绑定一个独立页面，同时记住它的 XAML 名称作用域，所以新页面上的 `on_click`、`on_change` 仍会生效。
- 当笔记列表发生增删时，`window.set_content(self.shell())` 重建整个外壳；`selected_tag`、`is_on` 等值都从 `self` 读取，所以选中状态不会丢。
- `ToggleSwitch("深色模式", is_on=self.dark, on_toggle=self.toggle_theme)` 的 `is_on` 必须来自状态；重建页面时才能保持开关位置。

**课后练习**：

1. 用 `json` 把 `self.notes` 保存到 `notes.json`，在 `__init__` 里读取。
2. 给笔记增加“置顶”布尔值，并让置顶笔记始终排在最前。
3. 在统计页显示最长的一条笔记标题。

## 常见错误排查

| 现象 | 原因 | 解决 |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'pywinui3'` | 用了没安装本库的解释器 | 用 `.venv\Scripts\python.exe`，或安装到当前 Python |
| 回调里修改了值，界面没变 | 只改了 Python 状态 | 调用 `window.set_text()` 或 `window.set_content(self.view())` |
| `KeyError: No control named ...` | `name` 拼错，或当前页面没有这个控件 | 确认 `Text(..., name="x")` 与 `set_text("x", ...)` 一致；重建后在新页面里也要有这个名称 |
| 新页面的按钮没反应 | 用了外层已保存的旧控件，或没有用 `window.build` | 重建页面用 `window.build(page)`，事件绑定交给 `FluentWindow` |
| 循环里的按钮都删除最后一项 | lambda 晚绑定 | 使用 `lambda index=index: ...` |
| 窗口提示缺少运行时 | 未安装 Windows App Runtime 2.7 | 按 README 的下载链接安装 |
| 回调抛异常但应用没退出 | `FluentWindow` 把异常写入 `pywinui3` logger | 开发时打开 `logging.basicConfig(level=logging.DEBUG)`，或传入 `on_error=` |

## 继续往哪里走

- 读[组件与 API 表](../README.md)，尝试 `InfoBar`、`Surface`、`Raw` 与额外 XAML 属性。
- 运行 [examples/gallery.py](../examples/gallery.py)，在画廊里找到你学过的每种组件。
- 将第 4 课的练习做完，再把笔记应用补上 JSON 持久化，就是你的第一个完整 PyWinUI3 小工具。
