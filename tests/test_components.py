from __future__ import annotations

import pytest

from pywinui3 import (
    Badge,
    BadgeTone,
    Button,
    ButtonVariant,
    Card,
    Divider,
    EventKind,
    Grid,
    GridItem,
    HStack,
    Icon,
    IconButton,
    IconName,
    InfoBar,
    NavigationItem,
    NavigationView,
    PageHeader,
    PaneDisplayMode,
    ProgressBar,
    ProgressRing,
    Raw,
    ScrollPage,
    Section,
    Slider,
    Spacer,
    Surface,
    Text,
    TextBox,
    TextTone,
    ToggleSwitch,
    Typography,
    VStack,
)


def test_text_uses_type_ramp_tone_and_escaping() -> None:
    xaml = Text("Hello <Fluent> & 'friends'", Typography.SUBTITLE, "secondary").to_xaml()
    assert 'FontSize="20"' in xaml
    assert 'LineHeight="28"' in xaml
    assert 'FontWeight="SemiBold"' in xaml
    assert 'Foreground="{ThemeResource TextFillColorSecondaryBrush}"' in xaml
    assert "Hello &lt;Fluent&gt; &amp; &#x27;friends&#x27;" in xaml
    assert 'TextWrapping="Wrap"' in xaml


def test_text_tone_accepts_enum_friendly_name_and_brush_key() -> None:
    assert "TextFillColorPrimaryBrush" in Text("a", tone=TextTone.PRIMARY).to_xaml()
    assert "AccentTextFillColorPrimaryBrush" in Text("a", tone="accent").to_xaml()
    assert "SystemFillColorSuccessBrush" in Text("a", tone="success").to_xaml()
    assert "MyCustomBrush" in Text("a", tone="MyCustomBrush").to_xaml()
    with pytest.raises(ValueError, match="Unknown text tone"):
        Text("a", tone="not-a-tone")


def test_text_validation_and_line_clamping() -> None:
    with pytest.raises(ValueError, match="max_lines"):
        Text("a", max_lines=0)
    with pytest.raises(ValueError, match="wrap=True"):
        Text("a", wrap=False, max_lines=2)
    xaml = Text("a", wrap=False, selectable=True, text_alignment="center").to_xaml()
    assert 'TextWrapping="NoWrap"' in xaml
    assert 'IsTextSelectionEnabled="True"' in xaml
    assert 'TextAlignment="Center"' in xaml
    clamped = Text("a", max_lines=2).to_xaml()
    assert 'MaxLines="2"' in clamped
    assert 'TextTrimming="CharacterEllipsis"' in clamped


def test_text_preserves_newlines_in_xaml_attributes() -> None:
    xaml = Text("line 1\nline 2").to_xaml()
    assert "line 1&#10;line 2" in xaml
    assert "line 1\nline 2" not in xaml


def test_layout_wraps_children_and_collects_bindings() -> None:
    calls: list[str] = []
    widget = VStack(
        Text("Title", Typography.SUBTITLE),
        Card(
            TextBox(on_change=lambda value: calls.append(value)),
            Button("Go", on_click=lambda: calls.append("click")),
        ),
        HStack(ToggleSwitch("Notify", on_toggle=lambda value: calls.append(value))),
        spacing=20,
        padding=16,
    )
    rendered = widget.render()
    assert [binding.event for binding in rendered.bindings] == [
        EventKind.TEXT,
        EventKind.CLICK,
        EventKind.TOGGLE,
    ]
    assert all(binding.name in rendered.xaml for binding in rendered.bindings)
    assert rendered.xaml.startswith("<StackPanel")
    assert 'Spacing="20"' in rendered.xaml
    assert 'Padding="16"' in rendered.xaml
    assert 'Orientation="Vertical"' in rendered.xaml
    assert "<Border" in rendered.xaml and "<FontIcon" not in rendered.xaml
    assert "Hello" not in rendered.xaml


def test_grid_positions_and_definitions() -> None:
    rendered = Grid(
        GridItem(Text("A"), row=1, column=1, row_span=2, column_span=3),
        rows=["Auto", "Auto", "Auto"],
        columns=["Auto", "*", "*", "2*"],
        spacing=8,
    ).render()
    assert rendered.xaml.count("<RowDefinition ") == 3
    assert '<ColumnDefinition Width="*"/>' in rendered.xaml
    assert '<ColumnDefinition Width="2*"/>' in rendered.xaml
    assert 'Grid.Row="1"' in rendered.xaml
    assert 'Grid.Column="1"' in rendered.xaml
    assert 'Grid.RowSpan="2"' in rendered.xaml
    assert 'Grid.ColumnSpan="3"' in rendered.xaml
    assert 'RowSpacing="8"' in rendered.xaml
    assert 'ColumnSpacing="8"' in rendered.xaml


def test_grid_infers_definitions_and_validates() -> None:
    inferred = Grid(Text("A"), rows=["Auto"], columns=["*"]).to_xaml()
    assert inferred.count("<RowDefinition ") == 1
    assert '<ColumnDefinition Width="*"/>' in inferred
    with pytest.raises(ValueError, match="columns needs"):
        Grid(GridItem(Text("A"), column=2), columns=["*"])
    with pytest.raises(ValueError, match="rows needs"):
        Grid(GridItem(Text("A"), row=1), rows=["Auto"])
    with pytest.raises(TypeError):
        Grid("not a widget")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        GridItem("not a widget")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="non-negative"):
        GridItem(Text("A"), row=-1)
    with pytest.raises(ValueError, match="at least 1"):
        GridItem(Text("A"), row_span=0)


def test_card_section_and_page_header() -> None:
    card = Card(
        Text("Body"),
        title="Card title",
        subtitle="Card subtitle",
        corner_radius=12,
        padding=24,
        spacing=10,
    ).to_xaml()
    assert 'Background="{ThemeResource CardBackgroundFillColorDefaultBrush}"' in card
    assert 'BorderBrush="{ThemeResource CardStrokeColorDefaultBrush}"' in card
    assert 'BorderThickness="1"' in card
    assert 'CornerRadius="12"' in card
    assert 'Padding="24"' in card
    assert 'FontSize="20"' in card  # subtitle heading uses the Fluent Subtitle step
    assert "Card subtitle" in card

    section = Section(Text("Content"), title="Section title", subtitle="Details").to_xaml()
    assert "<Border" not in section
    assert 'Orientation="Vertical"' in section
    assert "Section title" in section and "Details" in section

    rendered = PageHeader(
        "Page title",
        "Description",
        eyebrow="EYEBROW",
        actions=[Button("Action", on_click=lambda: None)],
    ).render()
    assert len(rendered.bindings) == 1
    assert rendered.bindings[0].event is EventKind.CLICK
    assert "Page title" in rendered.xaml
    assert "Description" in rendered.xaml
    assert "EYEBROW" in rendered.xaml
    assert "Grid.Column=\"1\"" in rendered.xaml


def test_scrollpage_variants() -> None:
    plain = ScrollPage(Text("Body"), spacing=18, padding=24).to_xaml()
    assert 'VerticalScrollBarVisibility="Auto"' in plain
    assert 'HorizontalScrollBarVisibility="Disabled"' in plain
    assert '<StackPanel Orientation="Vertical" Spacing="18" Padding="24"' in plain

    capped = ScrollPage(Text("Body"), padding=36, max_width=900).to_xaml()
    assert '<Grid Padding="36" HorizontalAlignment="Stretch">' in capped
    assert 'MaxWidth="900"' in capped
    assert 'HorizontalAlignment="Stretch"' in capped


def test_surface_resolves_theme_brushes_and_allows_escape_hatch() -> None:
    xaml = Surface(
        Icon(IconName.HOME),
        background="AccentFillColorDefaultBrush",
        border_brush="CardStrokeColorDefaultBrush",
        border_thickness=1,
        corner_radius=8,
        padding=4,
    ).to_xaml()
    assert 'Background="{ThemeResource AccentFillColorDefaultBrush}"' in xaml
    assert 'BorderBrush="{ThemeResource CardStrokeColorDefaultBrush}"' in xaml
    assert 'CornerRadius="8"' in xaml
    assert "FontIcon" in xaml
    assert 'Background="#112233"' in Surface(background="#112233").to_xaml()
    assert 'Background="Transparent"' in Surface(background="Transparent").to_xaml()
    assert Raw("<Grid/>").render().xaml == "<Grid/>"
    with pytest.raises(TypeError):
        Surface("not a widget")  # type: ignore[arg-type]


def test_buttons_variants_and_bindings() -> None:
    clicked: list[str] = []
    accent = Button("Go", variant=ButtonVariant.ACCENT, on_click=lambda: clicked.append("go"))
    rendered = accent.render()
    assert 'Style="{StaticResource AccentButtonStyle}"' in rendered.xaml
    assert 'Content="Go"' in rendered.xaml
    assert rendered.bindings[0].event is EventKind.CLICK
    assert f'x:Name="{rendered.bindings[0].name}"' in rendered.xaml
    assert 'AutomationProperties.Name="Go"' in rendered.xaml

    subtle = Button("Later", variant="subtle").to_xaml()
    assert 'Background="Transparent"' in subtle
    assert 'BorderThickness="0"' in subtle
    assert "AccentButtonStyle" not in Button("Standard").to_xaml()

    assert "StackPanel" in Button("Go", variant="accent", icon=IconName.PLAY).to_xaml()
    assert "TextOnAccentFillColorPrimaryBrush" in Button(
        "Go", variant="accent", icon=IconName.PLAY
    ).to_xaml()
    assert "\ue768" in Button("Go", icon=IconName.PLAY).to_xaml()
    assert 'IsEnabled="False"' in Button("Disabled", is_enabled=False).to_xaml()


def test_icon_button_defaults_and_accessibility() -> None:
    rendered = IconButton(
        IconName.SETTINGS,
        tooltip="Settings",
        name="gear",
        on_click=lambda: None,
    ).render()
    assert 'x:Name="gear"' in rendered.xaml
    assert 'Width="36"' in rendered.xaml and 'Height="36"' in rendered.xaml
    assert 'ToolTipService.ToolTip="Settings"' in rendered.xaml
    assert 'AutomationProperties.Name="Settings"' in rendered.xaml
    assert rendered.bindings[0].name == "gear"
    with pytest.raises(KeyError):
        IconButton("not-an-icon")


def test_toggle_switch_slider_and_textbox_bindings() -> None:
    toggle = ToggleSwitch(
        "Notifications",
        is_on=True,
        on_content="On",
        off_content="Off",
        on_toggle=lambda value: None,
    ).render()
    assert 'IsOn="True"' in toggle.xaml
    assert 'Header="Notifications"' in toggle.xaml
    assert 'OnContent="On"' in toggle.xaml and 'OffContent="Off"' in toggle.xaml
    assert toggle.bindings[0].event is EventKind.TOGGLE

    slider = Slider(
        minimum=0,
        maximum=10,
        value=4,
        step_frequency=2,
        header="Volume",
        on_change=lambda value: None,
    ).render()
    assert 'Minimum="0"' in slider.xaml and 'Maximum="10"' in slider.xaml
    assert 'Value="4"' in slider.xaml and 'StepFrequency="2"' in slider.xaml
    assert slider.bindings[0].event is EventKind.VALUE
    with pytest.raises(ValueError, match="maximum"):
        Slider(minimum=10, maximum=10)
    with pytest.raises(ValueError, match="value"):
        Slider(minimum=0, maximum=10, value=11)
    with pytest.raises(ValueError, match="step_frequency"):
        Slider(step_frequency=0)

    textbox = TextBox(
        text="hello",
        placeholder_text="Type…",
        header="Field",
        is_read_only=True,
        multiline=True,
        on_change=lambda value: None,
    ).render()
    assert 'Text="hello"' in textbox.xaml
    assert 'PlaceholderText="Type…"' in textbox.xaml
    assert 'IsReadOnly="True"' in textbox.xaml
    assert 'AcceptsReturn="True"' in textbox.xaml
    assert 'TextWrapping="Wrap"' in textbox.xaml
    assert textbox.bindings[0].event is EventKind.TEXT


def test_progress_infobar_badge_divider_and_spacer() -> None:
    assert 'Value="64"' in ProgressBar(value=64, maximum=100).to_xaml()
    assert 'IsIndeterminate="True"' in ProgressBar(is_indeterminate=True).to_xaml()
    with pytest.raises(ValueError, match="value"):
        ProgressBar(value=101)
    with pytest.raises(ValueError, match="maximum"):
        ProgressBar(maximum=0)

    ring = ProgressRing().to_xaml()
    assert 'Width="32"' in ring and 'Height="32"' in ring and 'IsActive="True"' in ring

    info = InfoBar(
        "Build",
        "Done",
        severity="success",
        is_closable=True,
        on_close=lambda: None,
    ).render()
    assert 'Severity="Success"' in info.xaml
    assert 'IsOpen="True"' in info.xaml and 'IsClosable="True"' in info.xaml
    assert info.bindings[0].event is EventKind.CLOSED
    with pytest.raises(ValueError):
        InfoBar("Oops", severity="bad")

    accent_badge = Badge("New", BadgeTone.ACCENT).to_xaml()
    assert 'Background="{ThemeResource AccentFillColorDefaultBrush}"' in accent_badge
    assert 'Foreground="{ThemeResource TextOnAccentFillColorPrimaryBrush}"' in accent_badge
    assert 'CornerRadius="999"' in accent_badge
    assert 'HorizontalAlignment="Left"' in accent_badge
    assert "SystemFillColorCriticalBackgroundBrush" in Badge("Error", "critical").to_xaml()
    assert 'Height="1"' in Divider().to_xaml()
    assert 'Width="24"' in Spacer(height=12, width=24).to_xaml()


def test_navigation_view_renders_items_footer_content_and_binding() -> None:
    footer = ToggleSwitch("Dark", name="theme_toggle", on_toggle=lambda value: None)
    rendered = NavigationView(
        [
            NavigationItem(tag="home", label="Home", icon=IconName.HOME),
            NavigationItem(tag="about", label="About"),
        ],
        selected_tag="home",
        on_navigate=lambda tag: None,
        content=Text("Page body", name="page_body"),
        pane_footer=footer,
        pane_title="Demo",
        pane_display_mode=PaneDisplayMode.LEFT,
        name="nav",
        open_pane_length=220,
    ).render()
    assert rendered.xaml.startswith("<NavigationView")
    assert 'x:Name="nav"' in rendered.xaml
    assert 'PaneDisplayMode="Left"' in rendered.xaml
    assert 'OpenPaneLength="220"' in rendered.xaml
    assert 'PaneTitle="Demo"' in rendered.xaml
    assert 'IsSettingsVisible="False"' in rendered.xaml
    assert 'IsBackButtonVisible="Collapsed"' in rendered.xaml
    assert 'IsTitleBarAutoPaddingEnabled="False"' in rendered.xaml
    assert "<NavigationView.MenuItems>" in rendered.xaml
    assert 'Content="Home"' in rendered.xaml and 'Tag="home"' in rendered.xaml
    assert 'IsSelected="True"' in rendered.xaml
    assert 'x:Name="page_body"' in rendered.xaml
    assert "<NavigationView.PaneFooter>" in rendered.xaml
    assert 'x:Name="theme_toggle"' in rendered.xaml
    events = [(binding.name, binding.event) for binding in rendered.bindings]
    assert ("nav", EventKind.NAVIGATE) in events
    assert ("theme_toggle", EventKind.TOGGLE) in events
    with pytest.raises(ValueError, match="selected_tag"):
        NavigationView([NavigationItem(tag="home", label="Home")], selected_tag="missing")
    with pytest.raises(TypeError):
        NavigationView(["home"])  # type: ignore[list-item]
    assert 'PaneDisplayMode="Top"' in NavigationView(
        [NavigationItem(tag="a", label="A")], pane_display_mode="top"
    ).to_xaml()


def test_default_names_are_unique_and_auto_named_controls_carry_bindings() -> None:
    buttons = [Button("A", on_click=lambda: None) for _ in range(5)]
    names = [button.name for button in buttons]
    assert len(set(names)) == 5
    for button in buttons:
        rendered = button.render()
        assert rendered.bindings[0].name == button.name
        assert f'x:Name="{button.name}"' in rendered.xaml


def test_common_layout_attributes_and_visibility() -> None:
    xaml = Text(
        "Hidden",
        visible=False,
        horizontal_alignment="center",
        vertical_alignment="Bottom",
        margin="4,8",
        width=180,
        min_height=32,
        max_width=240,
        CharacterSpacing=100,
    ).to_xaml()
    assert 'Visibility="Collapsed"' in xaml
    assert 'HorizontalAlignment="Center"' in xaml
    assert 'VerticalAlignment="Bottom"' in xaml
    assert 'Margin="4,8"' in xaml
    assert 'Width="180"' in xaml and 'MinHeight="32"' in xaml and 'MaxWidth="240"' in xaml
    assert 'CharacterSpacing="100"' in xaml
    with pytest.raises(ValueError, match="alignment"):
        Text("Bad", horizontal_alignment="diagonal")
    with pytest.raises(TypeError):
        VStack("Strings are not widgets").to_xaml()  # type: ignore[arg-type]


def test_unknown_alignments_and_children_types_are_rejected() -> None:
    with pytest.raises(ValueError):
        HStack(Text("A"), vertical_alignment="middle")
    with pytest.raises(TypeError):
        Card(object()).to_xaml()  # type: ignore[arg-type]
