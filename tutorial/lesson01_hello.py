"""第 1 课：第一个 PyWinUI3 程序。

运行：
    .\\.venv\\Scripts\\python.exe tutorial\\lesson01_hello.py

本课只学三件事：
1. 用 FluentApp 描述窗口。
2. build(window) 返回组件树。
3. 按钮回调里修改 Python 状态，并用 window.set_text 更新界面。
"""

from __future__ import annotations

from pywinui3 import (
    Backdrop,
    Button,
    ButtonVariant,
    Card,
    FluentApp,
    FluentWindow,
    HStack,
    IconName,
    ScrollPage,
    Text,
    TextTone,
    Theme,
    Typography,
    VStack,
)


class CounterApp(FluentApp):
    """把应用写成一个类：状态存在 self 上，界面由 view() 生成。"""

    def __init__(self) -> None:
        super().__init__(
            title="第 1 课 · Hello PyWinUI3",
            width=820,
            height=600,
            theme=Theme.LIGHT,
            backdrop=Backdrop.MICA,
            brand_mark="1",
        )
        self.count = 0
        self.window: FluentWindow | None = None

    def build(self, window: FluentWindow):
        # FluentWindow 已经创建并完成初始化，可以安全地保存起来。
        self.window = window
        return self.view()

    def view(self):
        return ScrollPage(
            Text("Hello, PyWinUI3!", Typography.TITLE_LARGE),
            Text(
                "窗口、布局和事件，全部是 Python 对象。",
                Typography.SUBTITLE,
                TextTone.SECONDARY,
            ),
            Card(
                VStack(
                    Text("你点击了", Typography.CAPTION, TextTone.SECONDARY),
                    # name="counter" 之后可以用 window.set_text("counter", ...) 找到它。
                    Text(str(self.count), Typography.DISPLAY, TextTone.ACCENT, name="counter"),
                    HStack(
                        Button(
                            "点我 +1",
                            variant=ButtonVariant.ACCENT,
                            icon=IconName.ADD,
                            on_click=self.increment,
                        ),
                        Button("清零", variant=ButtonVariant.SUBTLE, on_click=self.reset),
                        spacing=10,
                    ),
                    spacing=12,
                ),
                title="第一个交互",
                spacing=18,
            ),
            spacing=22,
            padding=36,
        )

    # 回调不需要接收参数；返回 None 即可。
    def increment(self) -> None:
        self.count += 1
        self._show_count()

    def reset(self) -> None:
        self.count = 0
        self._show_count()

    def _show_count(self) -> None:
        if self.window is not None:
            # 只更新一个 TextBlock，不必重建整个页面。
            self.window.set_text("counter", str(self.count))


app = CounterApp()

if __name__ == "__main__":
    raise SystemExit(app.run())

