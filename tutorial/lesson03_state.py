"""第 3 课：状态驱动的待办清单。

运行：
    .\\.venv\\Scripts\\python.exe tutorial\\lesson03_state.py

核心循环：
    用户操作 -> 回调修改 self.tasks -> set_content(self.view()) -> 新的界面

这是小型应用里最清晰的状态管理模式：界面永远是 self.tasks 的函数。
"""

from __future__ import annotations

from pywinui3 import (
    Backdrop,
    Button,
    ButtonVariant,
    Card,
    FluentApp,
    FluentWindow,
    Grid,
    GridItem,
    HStack,
    IconName,
    PageHeader,
    ProgressBar,
    ScrollPage,
    Text,
    TextBox,
    TextTone,
    Theme,
    Typography,
    VStack,
    Widget,
)


class TodoApp(FluentApp):
    def __init__(self) -> None:
        super().__init__(
            title="第 3 课 · 待办清单",
            width=960,
            height=720,
            theme=Theme.LIGHT,
            backdrop=Backdrop.MICA,
            brand_mark="3",
        )
        # 每项是 (文本, 是否完成)
        self.tasks: list[tuple[str, bool]] = [
            ("阅读 tutorial/README.md", False),
            ("运行 examples/gallery.py", True),
        ]
        self.draft = ""
        self.window: FluentWindow | None = None

    def build(self, window: FluentWindow):
        self.window = window
        return self.view()

    def view(self):
        total = len(self.tasks)
        done = sum(1 for _, is_done in self.tasks if is_done)
        percent = round(done * 100 / total) if total else 0

        rows: list[Widget] = [
            self.task_row(index, text, is_done)
            for index, (text, is_done) in enumerate(self.tasks)
        ]
        if not rows:
            rows.append(
                Text(
                    "还没有任务。写一件今天想完成的事，然后点击“添加任务”。",
                    Typography.BODY,
                    TextTone.SECONDARY,
                )
            )

        return ScrollPage(
            PageHeader(
                "今天要做的事",
                "输入文字、点击按钮，观察状态如何变成新的组件树。",
                eyebrow="LESSON 03 · STATE + EVENTS",
            ),
            VStack(
                ProgressBar(value=percent, maximum=100),
                Text(
                    f"已完成 {done} / {total} · {percent}%",
                    Typography.CAPTION,
                    TextTone.SECONDARY,
                    name="summary",
                ),
                spacing=8,
            ),
            Card(
                TextBox(
                    text=self.draft,
                    header="新任务",
                    placeholder_text="例如：写一个 PyWinUI3 小工具",
                    on_change=self.set_draft,
                    name="draft",
                ),
                HStack(
                    Button(
                        "添加任务",
                        variant=ButtonVariant.ACCENT,
                        icon=IconName.ADD,
                        on_click=self.add_task,
                    ),
                    Button(
                        "清空已完成",
                        variant=ButtonVariant.SUBTLE,
                        on_click=self.clear_done,
                        is_enabled=done > 0,
                    ),
                    spacing=10,
                ),
                title="添加",
                spacing=14,
            ),
            Card(
                *rows,
                title="任务清单",
                subtitle=f"完成 {done} / {total}",
                spacing=12,
            ),
            spacing=20,
            padding=32,
        )

    def task_row(self, index: int, text: str, is_done: bool) -> Widget:
        label = f"✓ {text}" if is_done else text
        return Grid(
            GridItem(
                Button(
                    "撤销" if is_done else "完成",
                    variant=ButtonVariant.SUBTLE,
                    on_click=lambda index=index: self.toggle_task(index),
                    vertical_alignment="center",
                )
            ),
            GridItem(
                Text(
                    label,
                    Typography.BODY,
                    TextTone.SECONDARY if is_done else TextTone.PRIMARY,
                    vertical_alignment="center",
                ),
                column=1,
            ),
            GridItem(
                Button(
                    "删除",
                    variant=ButtonVariant.SUBTLE,
                    on_click=lambda index=index: self.delete_task(index),
                    vertical_alignment="center",
                ),
                column=2,
            ),
            columns=["Auto", "*", "Auto"],
            column_spacing=10,
            vertical_alignment="center",
        )

    # ---------------------------------------------------------------- 事件回调
    def set_draft(self, value: str) -> None:
        # TextBox 每输入一个字符都会调用这里；只改状态，不重建界面。
        self.draft = value

    def add_task(self) -> None:
        text = self.draft.strip()
        if not text:
            return
        self.tasks.append((text, False))
        self.draft = ""
        self.refresh()

    def toggle_task(self, index: int) -> None:
        if 0 <= index < len(self.tasks):
            text, is_done = self.tasks[index]
            self.tasks[index] = (text, not is_done)
            self.refresh()

    def delete_task(self, index: int) -> None:
        if 0 <= index < len(self.tasks):
            del self.tasks[index]
            self.refresh()

    def clear_done(self) -> None:
        self.tasks = [task for task in self.tasks if not task[1]]
        self.refresh()

    def refresh(self) -> None:
        if self.window is not None:
            # 重新生成界面，并自动绑定新按钮上的回调。
            self.window.set_content(self.view())


app = TodoApp()

if __name__ == "__main__":
    raise SystemExit(app.run())

