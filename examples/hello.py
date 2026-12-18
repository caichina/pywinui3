"""A small, complete PyWinUI3 app: theme, card, buttons and live status."""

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


def on_greet(window) -> None:
    window.set_text("status", "你好，Fluent！按钮回调已在 Python 中执行。")


app = FluentApp(
    title="Hello, Fluent",
    width=860,
    height=600,
    theme=Theme.LIGHT,
    backdrop=Backdrop.MICA,
    brand_mark="H",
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
                    "切换系统明暗主题，或者点击下面的按钮：卡片、文字与标题栏都会保持 Fluent 风格。",
                    Typography.BODY,
                    TextTone.SECONDARY,
                ),
                HStack(
                    Button(
                        "打个招呼",
                        variant=ButtonVariant.ACCENT,
                        icon=IconName.MESSAGE,
                        on_click=lambda: on_greet(app.window),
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
