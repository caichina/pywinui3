from __future__ import annotations

from pywinui3._win32 import scale_for_dpi


def test_scale_for_dpi_at_common_windows_scalings() -> None:
    assert scale_for_dpi(1180, 96) == 1180
    assert scale_for_dpi(1180, 120) == 1475  # 125%
    assert scale_for_dpi(760, 120) == 950
    assert scale_for_dpi(1180, 144) == 1770  # 150%
    assert scale_for_dpi(1180, 192) == 2360  # 200%


def test_scale_for_dpi_preserves_gallery_minimum_size_in_physical_pixels() -> None:
    assert scale_for_dpi(940, 120) == 1175
    assert scale_for_dpi(620, 120) == 775
    assert scale_for_dpi(101, 150) == 158  # rounds to the nearest pixel

