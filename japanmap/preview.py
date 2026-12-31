"""Small shaded relief for the distribution package, with actual town positions."""

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .maps import BAY_CITIES, PROFILES, image_tile


def preview(elevation, profile, towns, info, ccw=False):
    size = min(1600, max(960, profile.size))
    h = np.asarray(Image.fromarray(elevation).resize((size, size), Image.Resampling.BOX), dtype=np.float32)
    palette = np.array(
        [
            [0, 17, 53, 76],
            [1, 121, 176, 139],
            [12, 87, 146, 109],
            [52, 60, 106, 82],
            [96, 153, 141, 100],
            [150, 189, 174, 145],
            [225, 250, 247, 235],
        ]
    )
    rgb = np.stack([np.interp(h, palette[:, 0], channel) for channel in palette.T[1:]], axis=-1)
    dy, dx = np.gradient(h)
    shade = np.clip(1 + (dy + dx) * 0.012, 0.60, 1.4)
    shade[h == 0] = 1
    image = Image.fromarray(np.clip(rgb * shade[..., None], 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(image)
    ink, cream, accent = "#0e2b40", "#fffbe9", "#ffae6a"
    font = ImageFont.load_default(size=round(size * 0.015))
    bay = profile == PROFILES["tokyo"]
    labels = (
        BAY_CITIES
        if bay
        else {
            "Sapporo",
            "Sendai",
            "Tokyo",
            "Osaka",
            "Fukuoka",
            "Naha",
            "Niigata",
            "Otsu",
            "Nagoya",
            "Kagoshima",
            "Hiroshima",
        }
    )
    points = []
    for t in reversed(towns):
        pos = info["towns"][t["name"]]
        row, col = image_tile(pos["x"], pos["y"], profile.size, ccw)
        x, y = round(col * size / profile.size), round(row * size / profile.size)
        major = t["name"] in labels
        r = 5 if major else 2 if t["city"] else 1
        draw.ellipse(
            (x - r, y - r, x + r, y + r), fill=accent if major else cream, outline=ink if r > 1 else None
        )
        if major:
            points.append((x, y, t["name"]))
    for x, y, name in points:
        left = name in {"Hiroshima", "Kagoshima", "Niigata", "Osaka", "Sapporo", "Yokohama"}
        draw.text(
            (x - 9 if left else x + 9, y - 22 if name == "Otsu" else y),
            name,
            fill=cream,
            font=font,
            anchor="rm" if left else "lm",
            stroke_width=2,
            stroke_fill=ink,
        )
    draw.rounded_rectangle((24, 24, 342, 112), radius=9, fill=ink)
    draw.text((42, 37), "TOKYO BAY" if bay else "JAPAN", font=ImageFont.load_default(size=31), fill=cream)
    draw.text(
        (43, 80),
        f"{profile.size} x {profile.size}    /    {len(towns)} towns    /    1950",
        font=ImageFont.load_default(size=16),
        fill=accent,
    )
    km = 10 if bay else 200
    x, y = size - 42, size - 42
    length = round(km * 1000 * size / (profile.size * profile.metres))
    draw.line((x - length, y, x, y), fill=cream, width=4)
    draw.text(
        (x - length // 2, y - 10),
        f"{km} km",
        anchor="mb",
        font=font,
        fill=cream,
        stroke_width=2,
        stroke_fill=ink,
    )
    return image
