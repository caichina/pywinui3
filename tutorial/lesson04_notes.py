"""第 4 课（阶段项目）：PyNotes 多页笔记应用。

运行：
    .\\.venv\\Scripts\\python.exe tutorial\\lesson04_notes.py

这一课把前面学的内容组合起来：
- 多页面：NavigationView + window.build(page)
- 共享状态：self.notes / self.current_page / self.dark
- 添加与删除：修改状态后用 window.set_content 重建外壳
- 主题切换：ToggleSwitch + window.set_theme
"""

from __future__ import annotations

from winrt.microsoft.ui.xaml.controls import NavigationView as NativeNavigationView

from pywinui3 import (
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
    IconName,
    NavigationItem,
    NavigationView,
    PageHeader,
    PaneDisplayMode,
    ScrollPage,
    Text,
    TextBox,
    TextTone,
    Theme,
    ToggleSwitch,
    Typography,
    VStack,
    Widget,
)


def metric(value: str, label: str, detail: str) -> Widget:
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


class NotesApp(FluentApp):
    PAGES = ("notes", "summary", "about")

    def __init__(self) -> None:
        super().__init__(
            title="第 4 课 · PyNotes",
            width=1120,
            height=740,
            min_width=900,
            min_height=600,
            theme=Theme.LIGHT,
            backdrop=Backdrop.MICA,
            brand_mark="4",
        )
        # 每条笔记是 (标题, 正文)。真实项目里可以再存成 JSON 文件。
        self.notes: list[tuple[str, str]] = [
            (
                "欢迎使用 PyNotes",
                "在左侧切换页面，在“笔记”页添加或删除笔记。\n切换深色模式时，标题栏和界面会一起更新。",
            )
        ]
        self.draft_title = ""
        self.draft_body = ""
        self.current_page = "notes"
        self.dark = False
        self.window: FluentWindow | None = None

    def build(self, window: FluentWindow):
        self.window = window
        return self.shell()

    # ---------------------------------------------------------------- 外壳与导航
    def shell(self) -> Widget:
        return NavigationView(
            [
                NavigationItem(tag="notes", label="笔记", icon=IconName.DOCUMENT),
                NavigationItem(tag="summary", label="统计", icon=IconName.PALETTE),
                NavigationItem(tag="about", label="关于", icon=IconName.INFO),
            ],
            selected_tag=self.current_page,
            on_navigate=self.navigate,
            content=self.page(self.current_page),
            pane_footer=self.footer(),
            pane_title="PyNotes",
            pane_display_mode=PaneDisplayMode.LEFT,
            is_pane_open=True,
            open_pane_length=220,
            name="notes_nav",
        )

    def footer(self) -> Widget:
        return VStack(
            Divider(),
            ToggleSwitch(
                "深色模式",
                is_on=self.dark,
                on_toggle=self.toggle_theme,
                name="notes_theme",
            ),
            Text("PyWinUI3 · Lesson 04", Typography.CAPTION, TextTone.TERTIARY),
            spacing=10,
            padding="12,8,12,16",
        )

    def navigate(self, tag: str) -> None:
        """Sidebar selection callback. Swaps only the NavigationView content."""

        if self.window is None or tag not in self.PAGES or tag == self.current_page:
            return
        self.current_page = tag
        # window.build() 加载独立名称作用域的页面，并绑定新页面上的事件。
        self.window.find("notes_nav").as_(NativeNavigationView).content = self.window.build(
            self.page(tag)
        )

    def toggle_theme(self, is_on: bool) -> None:
        self.dark = bool(is_on)
        if self.window is not None:
            self.window.set_theme(Theme.DARK if self.dark else Theme.LIGHT)

    def refresh(self) -> None:
        """State changed structurally: rebuild the shell so the current page stays selected."""

        if self.window is not None:
            self.window.set_content(self.shell())

    # ---------------------------------------------------------------- 页面分发
    def page(self, tag: str) -> Widget:
        if tag == "summary":
            return self.summary_page()
        if tag == "about":
            return self.about_page()
        return self.notes_page()

    # ---------------------------------------------------------------- 笔记页
    def notes_page(self) -> Widget:
        children: list[Widget] = [
            PageHeader(
                "我的笔记",
                "写一条新笔记，或者删除旧笔记。界面永远由 self.notes 决定。",
                eyebrow="LESSON 04 · NAVIGATION",
                actions=[Badge(f"共 {len(self.notes)} 条", BadgeTone.ACCENT)],
            ),
            Card(
                TextBox(
                    header="标题",
                    text=self.draft_title,
                    placeholder_text="给笔记起个名字",
                    on_change=self.set_title,
                    name="note_title",
                ),
                TextBox(
                    header="正文",
                    text=self.draft_body,
                    placeholder_text="写点什么……",
                    multiline=True,
                    min_height=104,
                    on_change=self.set_body,
                    name="note_body",
                ),
                HStack(
                    Button(
                        "保存笔记",
                        variant=ButtonVariant.ACCENT,
                        icon=IconName.ADD,
                        on_click=self.save_note,
                    ),
                    Button(
                        "清空草稿",
                        variant=ButtonVariant.SUBTLE,
                        on_click=self.clear_draft,
                    ),
                    spacing=10,
                ),
                title="新笔记",
                spacing=14,
            ),
        ]

        children.append(Text(f"全部笔记 · {len(self.notes)}", Typography.SUBTITLE))
        if not self.notes:
            children.append(
                Card(
                    Text(
                        "还没有笔记。写第一条吧。",
                        Typography.BODY,
                        TextTone.SECONDARY,
                    ),
                    title="全部笔记",
                    spacing=12,
                )
            )
        for index, (title, body) in enumerate(self.notes):
            children.append(
                Card(
                    Text(
                        body or "（无正文）",
                        Typography.BODY,
                        TextTone.SECONDARY,
                        wrap=True,
                    ),
                    Button(
                        "删除",
                        variant=ButtonVariant.SUBTLE,
                        icon=IconName.DELETE,
                        on_click=lambda index=index: self.delete_note(index),
                    ),
                    title=title,
                    spacing=10,
                )
            )

        return ScrollPage(*children, spacing=20, padding=30)

    def set_title(self, value: str) -> None:
        self.draft_title = value

    def set_body(self, value: str) -> None:
        self.draft_body = value

    def save_note(self) -> None:
        title = self.draft_title.strip() or "无标题"
        body = self.draft_body.strip()
        if title == "无标题" and not body:
            return
        # 新笔记放在最前面，列表里能马上看到。
        self.notes.insert(0, (title, body))
        self.draft_title = ""
        self.draft_body = ""
        self.refresh()

    def clear_draft(self) -> None:
        self.draft_title = ""
        self.draft_body = ""
        self.refresh()

    def delete_note(self, index: int) -> None:
        if 0 <= index < len(self.notes):
            del self.notes[index]
            self.refresh()

    # ---------------------------------------------------------------- 统计页
    def summary_page(self) -> Widget:
        count = len(self.notes)
        chars = sum(len(body) for _, body in self.notes)
        average = round(chars / count) if count else 0
        latest_title = self.notes[0][0] if self.notes else "暂无笔记"
        return ScrollPage(
            PageHeader(
                "统计",
                "这是第二个页面：内容由同一个 self.notes 计算出来。",
                eyebrow="LESSON 04 · STATE",
            ),
            Grid(
                GridItem(metric(str(count), "条笔记", "保存在内存里")),
                GridItem(metric(str(chars), "总字符", "不含标题"), column=1),
                GridItem(metric(str(average), "平均字数", "每条笔记"), column=2),
                columns=["*", "*", "*"],
                column_spacing=16,
            ),
            Card(
                VStack(
                    Text("最新的一条", Typography.CAPTION, TextTone.SECONDARY),
                    Text(latest_title, Typography.SUBTITLE),
                    Text(
                        "试试回到“笔记”页添加一条，再切回来看看数字。",
                        Typography.BODY,
                        TextTone.SECONDARY,
                    ),
                    spacing=8,
                ),
                title="概览",
                spacing=14,
            ),
            spacing=24,
            padding=30,
        )

    # ---------------------------------------------------------------- 关于页
    def about_page(self) -> Widget:
        return ScrollPage(
            PageHeader(
                "关于这个项目",
                "你已经把窗口、布局、状态、事件、多页导航和主题切换用在了一起。",
                eyebrow="LESSON 04 · ABOUT",
            ),
            Card(
                VStack(
                    Text("① 页面切换", Typography.BODY_STRONG),
                    Text(
                        "NavigationView 的 on_navigate 收到 tag；"
                        "window.build(page) 负责生成新页面并绑定事件。",
                        Typography.BODY,
                        TextTone.SECONDARY,
                    ),
                    Divider(),
                    Text("② 状态重建", Typography.BODY_STRONG),
                    Text(
                        "保存或删除笔记后，window.set_content(self.shell()) "
                        "重建外壳；selected_tag 和 is_on 来自 self。",
                        Typography.BODY,
                        TextTone.SECONDARY,
                    ),
                    Divider(),
                    Text("③ 下一步练习", Typography.BODY_STRONG),
                    Text(
                        "把 self.notes 保存到 JSON 文件，启动时读回来；"
                        "或者给笔记增加“置顶”字段与编辑按钮。",
                        Typography.BODY,
                        TextTone.SECONDARY,
                    ),
                    spacing=10,
                ),
                title="本课复习",
                spacing=16,
            ),
            spacing=24,
            padding=30,
        )


app = NotesApp()

if __name__ == "__main__":
    raise SystemExit(app.run())

