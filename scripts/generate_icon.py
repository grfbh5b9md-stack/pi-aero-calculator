"""生成应用图标：assets/icon.png、icon.ico、icon.icns（需要 Pillow 与系统 Georgia 字体）。

用法：python3 scripts/generate_icon.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
S = 2048  # 以 2 倍尺寸绘制后缩小，得到平滑边缘


def _font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
        "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
        "/Library/Fonts/Georgia Bold.ttf",
        "C:/Windows/Fonts/georgiab.ttf",
        "C:/Windows/Fonts/timesbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    raise SystemExit("找不到可用的粗体衬线字体，请安装 Georgia 后重试")


def _vertical_gradient(size: tuple[int, int], stops: list[tuple[float, tuple[int, int, int, int]]]) -> Image.Image:
    w, h = size
    img = Image.new("RGBA", (w, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                k = (t - p0) / max(1e-9, p1 - p0)
                col = tuple(int(round(c0[j] + (c1[j] - c0[j]) * k)) for j in range(4))
                break
        else:
            col = stops[-1][1]
        for x in range(w):
            px[x, y] = col
    return img


def build_icon() -> Image.Image:
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # 圆角方形玻璃底板
    margin = 86
    radius = 430
    tile_box = (margin, margin, S - margin, S - margin)
    tile_w = tile_box[2] - tile_box[0]

    base = _vertical_gradient(
        (tile_w, tile_w),
        [
            (0.00, (178, 235, 255, 255)),
            (0.16, (102, 199, 255, 255)),
            (0.42, (46, 152, 238, 255)),
            (0.70, (20, 100, 204, 255)),
            (1.00, (7, 46, 118, 255)),
        ],
    )

    mask = Image.new("L", (tile_w, tile_w), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, tile_w - 1, tile_w - 1), radius=radius, fill=255)

    tile = Image.new("RGBA", (tile_w, tile_w), (0, 0, 0, 0))
    tile.paste(base, (0, 0), mask)

    # 左上角冷白光斑
    glow = Image.new("RGBA", (tile_w, tile_w), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-250, -420, 1150, 720), fill=(225, 248, 255, 96))
    glow = glow.filter(ImageFilter.GaussianBlur(150))
    glow.putalpha(ImageChops.multiply(glow.getchannel("A"), mask))
    tile = Image.alpha_composite(tile, glow)

    # 顶部玻璃高光弧（两层叠加：一层柔和穹顶 + 一层更亮的上沿）
    dome = Image.new("RGBA", (tile_w, tile_w), (0, 0, 0, 0))
    ImageDraw.Draw(dome).ellipse(
        (tile_w * 0.015, -tile_w * 0.88, tile_w * 0.985, tile_w * 0.455),
        fill=(255, 255, 255, 74),
    )
    dome = dome.filter(ImageFilter.GaussianBlur(22))
    dome.putalpha(ImageChops.multiply(dome.getchannel("A"), mask))
    tile = Image.alpha_composite(tile, dome)

    gloss = Image.new("RGBA", (tile_w, tile_w), (0, 0, 0, 0))
    ImageDraw.Draw(gloss).ellipse(
        (tile_w * 0.07, -tile_w * 0.37, tile_w * 0.93, tile_w * 0.255),
        fill=(255, 255, 255, 112),
    )
    gloss = gloss.filter(ImageFilter.GaussianBlur(26))
    gloss.putalpha(ImageChops.multiply(gloss.getchannel("A"), mask))
    tile = Image.alpha_composite(tile, gloss)

    # 底部内发光
    bottom = Image.new("RGBA", (tile_w, tile_w), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bottom)
    bd.ellipse((tile_w * 0.06, tile_w * 0.60, tile_w * 0.94, tile_w * 1.16), fill=(80, 200, 255, 84))
    bottom = bottom.filter(ImageFilter.GaussianBlur(110))
    bottom.putalpha(ImageChops.multiply(bottom.getchannel("A"), mask))
    tile = Image.alpha_composite(tile, bottom)

    # 内描边与顶部亮线
    edge = Image.new("RGBA", (tile_w, tile_w), (0, 0, 0, 0))
    ed = ImageDraw.Draw(edge)
    ed.rounded_rectangle((5, 5, tile_w - 6, tile_w - 6), radius=radius - 5, outline=(234, 249, 255, 190), width=10)
    ed.rounded_rectangle((26, 26, tile_w - 27, tile_w - 27), radius=radius - 26, outline=(255, 255, 255, 46), width=6)
    tile = Image.alpha_composite(tile, edge)

    # 中央 π：高斯阴影 + 白到冰蓝的渐变
    glyph_font = _font(1120)
    glyph_layer = Image.new("RGBA", (tile_w, tile_w), (0, 0, 0, 0))
    draw = ImageDraw.Draw(glyph_layer)
    bbox = draw.textbbox((0, 0), "π", font=glyph_font)
    gw, gh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    gx = (tile_w - gw) / 2 - bbox[0]
    gy = (tile_w - gh) / 2 - bbox[1] - 26

    shadow = Image.new("RGBA", (tile_w, tile_w), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.text((gx + 6, gy + 36), "π", font=glyph_font, fill=(2, 28, 72, 165))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    tile = Image.alpha_composite(tile, shadow)

    glyph_mask = Image.new("L", (tile_w, tile_w), 0)
    ImageDraw.Draw(glyph_mask).text((gx, gy), "π", font=glyph_font, fill=255)
    glyph_grad = _vertical_gradient(
        (tile_w, tile_w),
        [(0.0, (255, 255, 255, 255)), (0.55, (246, 253, 255, 255)), (1.0, (186, 232, 255, 255))],
    )
    glyph = Image.new("RGBA", (tile_w, tile_w), (0, 0, 0, 0))
    glyph.paste(glyph_grad, (0, 0), glyph_mask)
    tile = Image.alpha_composite(tile, glyph)

    # 左上角小高光（略微旋转的椭圆反光）
    spark = Image.new("RGBA", (tile_w, tile_w), (0, 0, 0, 0))
    ImageDraw.Draw(spark).ellipse((tile_w * 0.10, tile_w * 0.075, tile_w * 0.275, tile_w * 0.135), fill=(255, 255, 255, 155))
    spark = spark.filter(ImageFilter.GaussianBlur(16))
    spark = spark.rotate(-18, resample=Image.Resampling.BICUBIC, center=(tile_w * 0.19, tile_w * 0.11))
    spark.putalpha(ImageChops.multiply(spark.getchannel("A"), mask))
    tile = Image.alpha_composite(tile, spark)

    # 重新套一次外轮廓，保证边缘干净
    tile.putalpha(mask)
    canvas.alpha_composite(tile, (margin, margin))
    return canvas.resize((1024, 1024), Image.Resampling.LANCZOS)


def save_outputs(icon: Image.Image) -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    png_path = ASSETS / "icon.png"
    icon.save(png_path)

    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    icon.save(ASSETS / "icon.ico", format="ICO", sizes=ico_sizes)

    icns_path = ASSETS / "icon.icns"
    iconutil = shutil.which("iconutil")
    if iconutil:
        iconset = ASSETS / "icon.iconset"
        if iconset.exists():
            shutil.rmtree(iconset)
        iconset.mkdir()
        specs = [
            ("icon_16x16.png", 16), ("icon_16x16@2x.png", 32),
            ("icon_32x32.png", 32), ("icon_32x32@2x.png", 64),
            ("icon_128x128.png", 128), ("icon_128x128@2x.png", 256),
            ("icon_256x256.png", 256), ("icon_256x256@2x.png", 512),
            ("icon_512x512.png", 512), ("icon_512x512@2x.png", 1024),
        ]
        for filename, size in specs:
            icon.resize((size, size), Image.Resampling.LANCZOS).save(iconset / filename)
        subprocess.run([iconutil, "-c", "icns", str(iconset), "-o", str(icns_path)], check=True)
        shutil.rmtree(iconset)
    else:
        try:
            icon.save(icns_path, format="ICNS")
        except Exception as exc:  # pragma: no cover
            print("跳过 ICNS 生成：", exc)
    print("图标已生成：", ", ".join(str(p.name) for p in (png_path, ASSETS / "icon.ico", icns_path) if p.exists()))


if __name__ == "__main__":
    if "--from-png" in sys.argv:
        save_outputs(Image.open(ASSETS / "icon.png").convert("RGBA"))
    else:
        save_outputs(build_icon())
