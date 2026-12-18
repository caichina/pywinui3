from __future__ import annotations

import pytest

import pywinui3
from pywinui3 import FluentApp, Text
from pywinui3._version import __version__
from pywinui3.gallery import _NAV_ITEMS, GalleryApp
from pywinui3.theme import Backdrop, Theme


def test_public_api_exports_are_resolvable_and_unique() -> None:
    assert len(pywinui3.__all__) == len(set(pywinui3.__all__))
    for name in pywinui3.__all__:
        assert hasattr(pywinui3, name), name
    assert pywinui3.__version__ == __version__ == "0.1.0"


def test_app_build_default_content_and_callable_content() -> None:
    widget = Text("Hello")
    app = FluentApp(content=widget)
    assert app.build(None) is widget  # type: ignore[arg-type]

    def factory(window):
        return Text(f"window={window}")

    app = FluentApp(content=factory)
    assert app.build("sentinel").to_xaml().find("window=sentinel") != -1  # type: ignore[arg-type]
    assert app.window is None
    assert app.exit_code == 0
    app.exit()  # harmless before run


def test_app_configuration_validation_and_defaults() -> None:
    app = FluentApp(title="Demo", theme="dark", backdrop="acrylic", width=900, height=620)
    assert app.theme is Theme.DARK
    assert app.backdrop is Backdrop.ACRYLIC
    assert (app.width, app.height) == (900, 620)
    with pytest.raises(ValueError):
        FluentApp(theme="neon")
    with pytest.raises(ValueError):
        FluentApp(backdrop="glass")


def test_gallery_pages_render_with_expected_bindings() -> None:
    app = GalleryApp()
    assert app.theme is Theme.LIGHT
    assert app.backdrop is Backdrop.MICA
    assert [item.tag for item in _NAV_ITEMS] == [
        "overview",
        "components",
        "foundations",
        "about",
    ]
    pages = {item.tag: app._page(item.tag).render() for item in _NAV_ITEMS}
    assert len(pages) == 4
    assert all(len(rendered.xaml) > 5000 for rendered in pages.values())
    assert len(pages["overview"].bindings) == 2
    assert len(pages["components"].bindings) >= 8
    assert "字体阶梯" in pages["foundations"].xaml
    assert "架构一览" in pages["about"].xaml
    assert "gallery_action_status" in pages["overview"].xaml
    assert "gallery_greeting" in pages["components"].xaml
    assert "gallery_greeting" not in pages["about"].xaml


def test_gallery_unknown_page_falls_back_to_overview() -> None:
    app = GalleryApp()
    fallback = app._page("missing").render()
    overview = app._page("overview").render()
    assert "FLUENT DESIGN SYSTEM" in fallback.xaml
    assert len(fallback.xaml) == len(overview.xaml)


def test_gallery_callbacks_are_safe_before_window_exists() -> None:
    app = GalleryApp()
    app._action("no window")
    app._on_name_changed("Ada")
    app._on_notifications_toggled(True)
    app._on_volume_changed(50)
    app._apply_dark(True)
    assert app._dark is True

