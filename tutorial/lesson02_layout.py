"""第 2 课：用 Fluent 组件搭一页仪表盘。

运行：
    .\\.venv\\Scripts\\python.exe tutorial\\lesson02_layout.py

本课重点是布局组件，没有动态状态：
- ScrollPage  可滚动的页面
- PageHeader  页面标题区
- VStack / HStack  一维堆叠
- Grid / GridItem  行列网格
- Card / Badge / ProgressBar / Icon  内容与反馈
"""

from __future__ import annotations

from pywinui3 import (
    Backdrop,
    Badge,
    BadgeTone,
    Card,
    FluentApp,
    FluentWindow,
    Grid,
    GridItem,
    HStack,
    Icon,
    IconName,
    PageHeader,
    ProgressBar,
    ScrollPage,
    Text,
    TextTone,
    Theme,
    Typography,
    VStack,
    Widget,
)


def metric(value: str, label: str, detail: str) -> Widget:
    """一个可复用的“数字 + 说明”卡片。"""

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


def habit_row(title: str, time: str, done: bool) -> Widget:
    """用 Grid 把图标、两行文字和徽章排成一列。"""

    return Grid(
        GridItem(
            Icon(
                IconName.CHECKMARK if done else IconName.CLOCK,
                size=20,
                tone=TextTone.SUCCESS if done else TextTone.SECONDARY,
                vertical_alignment="center",
            )
        ),
        GridItem(
            VStack(
                Text(title, Typography.BODY_STRONG),
                Text(time, Typography.CAPTION, TextTone.SECONDARY),
                spacing=2,
            ),
            column=1,
        ),
        GridItem(
            Badge(
                "已完成" if done else "待完成",
                BadgeTone.SUCCESS if done else BadgeTone.NEUTRAL,
            ),
            column=2,
        ),
        columns=["Auto", "*", "Auto"],
        column_spacing=12,
    )


class DashboardApp(FluentApp):
    def __init__(self) -> None:
        super().__init__(
            title="第 2 课 · 今日习惯",
            width=1120,
            height=720,
            theme=Theme.LIGHT,
            backdrop=Backdrop.MICA,
            brand_mark="2",
        )

    def build(self, window: FluentWindow):
        return ScrollPage(
            PageHeader(
                "今日习惯",
                "只用布局组件，不写任何状态逻辑。",
                eyebrow="LESSON 02 · LAYOUT",
                actions=[Badge("静态布局", BadgeTone.ACCENT)],
            ),
            Grid(
                GridItem(metric("3", "个习惯", "今天的计划")),
                GridItem(metric("2", "已完成", "还差最后一步"), column=1),
                GridItem(metric("67%", "完成率", "进度不错"), column=2),
                columns=["*", "*", "*"],
                column_spacing=16,
            ),
            Grid(
                GridItem(
                    Card(
                        habit_row("阅读 20 分钟", "07:30 · 学习", True),
                        habit_row("散步 6000 步", "12:15 · 健康", True),
                        habit_row("写一段 PyWinUI3", "20:00 · 创作", False),
                        title="今天的习惯",
                        subtitle="Grid 的星号列会把剩余宽度分给文字区域。",
                        spacing=16,
                    )
                ),
                GridItem(
                    Card(
                        VStack(
                            Text("连续 5 天", Typography.SUBTITLE),
                            Text(
                                "这周只差最后一个习惯。",
                                Typography.BODY,
                                TextTone.SECONDARY,
                            ),
                            ProgressBar(value=67, maximum=100),
                            HStack(
                                Badge("本周 5/7", BadgeTone.SUCCESS),
                                Badge("连续打卡", BadgeTone.ACCENT),
                                spacing=8,
                            ),
                            spacing=14,
                        ),
                        title="本周进度",
                        spacing=16,
                    ),
                    column=1,
                ),
                columns=["2*", "*"],
                column_spacing=16,
            ),
            Card(
                HStack(
                    Icon(IconName.INFO, size=18, tone=TextTone.ACCENT),
                    Text(
                        "试试修改 row_spacing、column_spacing 和 Card 的 padding，再运行看看变化。",
                        Typography.BODY,
                        TextTone.SECONDARY,
                    ),
                    spacing=12,
                    vertical_alignment="center",
                ),
                title="动手调一调",
                spacing=14,
            ),
            spacing=24,
            padding=32,
        )


app = DashboardApp()

if __name__ == "__main__":
    raise SystemExit(app.run())

