#!/usr/bin/env python3
"""用 zlib + struct 手写 PNG，生成/重建 fixtures 里的图片素材。

用法：python3 tests/fixtures/make_png.py
测试也可以 `from make_png import write_png` 现场造图。
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent


def png_bytes(width, height, alpha=False, color=(200, 60, 60)):
    """返回一张纯色 PNG 的字节串。alpha=True 时用 RGBA（color type 6）。"""
    if alpha:
        color_type = 6
        pixel = bytes(color) + b"\xff"
    else:
        color_type = 2
        pixel = bytes(color)
    raw = b"".join(b"\x00" + pixel * width for _ in range(height))

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def write_png(path, width, height, alpha=False, color=(200, 60, 60)):
    """写一张 PNG 到 path（父目录自动创建）。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png_bytes(width, height, alpha=alpha, color=color))
    return path


def main():
    # 合规素材：icon 512x512、feature graphic 1024x500、两张 1080x1920 截图
    good = FIXTURES / "assets" / "good"
    write_png(good / "images" / "icon.png", 512, 512, color=(20, 120, 200))
    write_png(good / "images" / "featureGraphic.png", 1024, 500, color=(20, 120, 200))
    write_png(good / "phoneScreenshots" / "01.png", 1080, 1920, color=(250, 250, 250))
    write_png(good / "phoneScreenshots" / "02.png", 1080, 1920, color=(240, 245, 250))

    # 违规素材：icon 256、feature 800x400、带 alpha 截图、过小截图
    bad = FIXTURES / "assets" / "bad"
    write_png(bad / "images" / "icon.png", 256, 256)
    write_png(bad / "images" / "featureGraphic.png", 800, 400)
    write_png(bad / "phoneScreenshots" / "alpha.png", 1080, 1920, alpha=True)
    write_png(bad / "phoneScreenshots" / "small.png", 200, 300)

    # bad-app 的 fastlane 图形素材（供 PLAY-D02 命中）
    bad_app = FIXTURES / "bad-app" / "fastlane" / "metadata" / "android" / "en-US" / "images"
    write_png(bad_app / "icon.png", 256, 256)
    write_png(bad_app / "featureGraphic.png", 800, 400)
    write_png(bad_app / "phoneScreenshots" / "01.png", 1080, 1920)

    # metadata 文案：good 全部在限制内；bad 标题 40、短描述 100、完整描述 4200、
    # What's new 520 字符。
    meta_good = FIXTURES / "assets" / "metadata-good" / "android" / "en-US"
    meta_good.mkdir(parents=True, exist_ok=True)
    (meta_good / "title.txt").write_text("Clean App", encoding="utf-8")
    (meta_good / "short_description.txt").write_text("A short and compliant description.", encoding="utf-8")
    (meta_good / "full_description.txt").write_text("完整的合规描述。" * 20, encoding="utf-8")
    (meta_good / "changelogs").mkdir(exist_ok=True)
    (meta_good / "changelogs" / "3.txt").write_text("Bug fixes and stability improvements.", encoding="utf-8")

    meta_bad = FIXTURES / "assets" / "metadata-bad" / "android" / "en-US"
    meta_bad.mkdir(parents=True, exist_ok=True)
    (meta_bad / "title.txt").write_text("T" * 40, encoding="utf-8")
    (meta_bad / "short_description.txt").write_text("S" * 100, encoding="utf-8")
    (meta_bad / "full_description.txt").write_text("F" * 4200, encoding="utf-8")
    (meta_bad / "changelogs").mkdir(exist_ok=True)
    (meta_bad / "changelogs" / "3.txt").write_text("W" * 520, encoding="utf-8")

    print("fixtures 图片与 metadata 已生成")


if __name__ == "__main__":
    main()
