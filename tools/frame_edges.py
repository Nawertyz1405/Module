"""Finish blank margins of approved source layouts without changing their windows."""
from PIL import Image, ImageDraw, ImageFilter, ImageColor

# Native 1080px sources. Each width is the exact solid margin, before resampling.
BANDS = {
    "cars_2": (174, "#347dc9", "#ffcb37"),
    "conan_2": (176, "#243874", "#ffda72"),
    "doraemon_1": (135, "#42b2fb", "#ff96bf"),
    "elsa_4": (22, "#829ed7", "#e9ffff"),
    "one_piece_2": (176, "#bb713e", "#ffeab6"),
    "pokemon_2": (176, "#66ac68", "#ffdd45"),
    "pororo_3": (244, "#469cef", "#ffd644"),
    "spongebob_2": (166, "#24add7", "#fff072"),
    "tom_jerry_1": (108, "#ff9c42", "#57adff"),
}


def _border(width, color, accent):
    # Draw in native coordinates. Crop at the outer edge to continue the pattern.
    strip = Image.new("RGBA", (width, 1080), color)
    pen = ImageDraw.Draw(strip)
    tint = tuple(round(v * .82 + 255 * .18) for v in ImageColor.getrgb(color))
    for y in range(-90, 1350, 90):
        pen.polygon([(0,y), (width,y-width), (width,y+38-width), (0,y+38)], tint)
    if width < 40:
        for y in range(0,1080,38):
            pen.ellipse((6,y,15,y+9), accent)
        return strip
    for i in range(9):
        x = round(width * (.36 if i % 2 else .62))
        y = 60 + 120*i
        r = min(width//5, 32)
        pen.ellipse((width-x-6,y+45,width-x+6,y+57), "white")
        pen.ellipse((x-4,y-55,x+4,y-47), accent)
        if i % 3 == 1:
            pen.ellipse((x-r,y-r,x+r,y+r), outline="white", width=5)
            pen.ellipse((x-r//2,y-r//2,x-3,y-3), "white")
        else:
            pen.polygon([(x+round(a*r),y+round(b*r)) for a,b in
                         [(0,-1.2),(.3,-.3),(1,0),(.3,.3),(0,1.2),(-.3,.3),(-1,0),(-.3,-.3)]],
                        accent if i % 2 else "white")
    pen.rectangle((width-6,0,width-1,1079), "white")
    return strip


def finish_edges(name, image, slots):
    if name == "than_tuong_neymar" and image.size == (2160,2160):
        # Only replace the stretched columns outside the original 1122:1402 artwork.
        margin = (2160 - round(2160*1122/1402)) // 2
        if all(x >= margin and x+w <= 2160-margin for x,y,w,h in slots):
            side = Image.new("RGBA", (margin,2160), "#151515")
            draw = ImageDraw.Draw(side)
            for i, c in enumerate(("#00994c", "#ffce19", "#2c4497")):
                draw.rectangle((margin-54+i*18,0,margin-37+i*18,2159), c)
            image.paste(side, (0,0))
            image.paste(side.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (2160-margin,0))
        return image
    key = name.removeprefix("tuoi_tho_")
    if key not in BANDS or image.size != (1080,1080):
        return image
    width, color, accent = BANDS[key]
    horizontal = key == "pororo_3"
    if any(start < width or start+span > 1080-width for start,span in
           ((y,h) if horizontal else (x,w) for x,y,w,h in slots)):
        return image
    work = image.transpose(Image.Transpose.TRANSPOSE) if horizontal else image.copy()
    for x in (0,1080-width):
        if work.crop((x,0,x+width,1080)).getcolors(1) is None:
            return image  # The owner replaced the source with a finished design.
    strip = _border(width, color, accent)
    work.paste(strip,(0,0))
    work.paste(strip.transpose(Image.Transpose.ROTATE_180),(1080-width,0))
    # Enhance local contrast. Preserve transparency and antialiased contours.
    detail = work.filter(ImageFilter.UnsharpMask(radius=1.2, percent=55, threshold=4))
    detail.putalpha(work.getchannel("A"))
    return detail.transpose(Image.Transpose.TRANSPOSE) if horizontal else detail
