from PIL import Image, ImageDraw

S = 2048
FINAL = 512


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rounded_mask(size, radius):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    return m


def main():
    top = (0, 74, 58)      # #004A3A
    bottom = (19, 170, 82)  # #13AA52
    grad = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(grad)
    for y in range(S):
        d.line([(0, y), (S, y)], fill=lerp(top, bottom, y / (S - 1)))

    icon = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    icon.paste(grad, (0, 0), rounded_mask(S, 360))
    draw = ImageDraw.Draw(icon)

    white = (245, 255, 250, 255)
    mint = (198, 244, 225, 255)

    # Database cylinder
    cx, rx, ry = 940, 250, 84
    top_y, bottom_y = 620, 1330
    draw.ellipse([cx - rx, top_y - ry, cx + rx, top_y + ry], fill=white)
    draw.rectangle([cx - rx, top_y, cx + rx, bottom_y], fill=white)
    draw.ellipse([cx - rx, bottom_y - ry, cx + rx, bottom_y + ry], fill=white)

    # Disk separators (lower half arcs)
    for y in (870, 1090):
        draw.arc(
            [cx - rx, y - ry, cx + rx, y + ry],
            start=0,
            end=180,
            fill=(10, 122, 85, 255),
            width=18,
        )

    # Magnifying glass
    mx, my, mr = 1470, 1350, 215
    ring = 78
    draw.ellipse([mx - mr, my - mr, mx + mr, my + mr], outline=white, width=ring)

    # Handle
    hx1, hy1 = mx + 150, my + 150
    hx2, hy2 = mx + 330, my + 330
    draw.line([(hx1, hy1), (hx2, hy2)], fill=mint, width=92)
    for (x, y) in ((hx1, hy1), (hx2, hy2)):
        draw.ellipse([x - 46, y - 46, x + 46, y + 46], fill=mint)

    out = icon.resize((FINAL, FINAL), Image.LANCZOS)
    path = (
        "D:/HASSAN/Mech/SL/ML/Projects/Text-to-Query Agents with MongoDB and LangGraph/"
        "text2query-agent/media/logo.png"
    )
    out.save(path, "PNG", optimize=True)
    print("saved", path)


if __name__ == "__main__":
    main()
