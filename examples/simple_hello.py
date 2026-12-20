"""PyWinUI3 的 Tkinter 风格最简示例。

直接运行：
    python examples/simple_hello.py
"""

from pywinui3.simple import Button, Checkbutton, Entry, Label, Progressbar, Window

win = Window("PyWinUI3 · 简单写法", width=620, height=540, theme="light")

Label(win, "PyWinUI3", style="title").pack(pady=(0, 2))
Label(win, "像 Tkinter 一样，写出原生 WinUI 3 界面。", color="secondary").pack(pady=(0, 16))

Label(win, "你的名字", style="body_strong").pack(fill="x")
name = Entry(win, placeholder="例如：小明").pack(fill="x")
greeting = Label(win, "你好，世界！", style="subtitle").pack(fill="x", pady=(16, 8))
progress = Progressbar(win, value=0, maximum=100).pack(fill="x")


def toggle_highlight() -> None:
    greeting.config(color="accent" if highlight.get() else "primary")


def greet() -> None:
    who = name.get().strip() or "世界"
    greeting.config(text=f"你好，{who}！")
    progress.set(min(100, 20 + len(who) * 12))


Button(win, "打个招呼", command=greet, accent=True).pack(pady=(16, 8))
highlight = Checkbutton(win, "使用强调色", command=toggle_highlight).pack()

if __name__ == "__main__":
    raise SystemExit(win.mainloop())
