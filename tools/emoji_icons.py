"""Emoji icons for the filter menu (replaces the letter tiles).

Glyphs come from Noto Color Emoji (SIL Open Font License), rendered locally to PNG.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

EMOJI = {
    # reference / Locket effects
    "stk_rose_flower": "🌹", "stk_spooky_ghost": "👻", "stk_pirate_hat": "🏴‍☠️", "stk_volcano_lava": "🌋",
    "stk_rain_storm": "⛈️", "stk_fortnite_llama": "🦙", "stk_watercolor_art": "🎨", "stk_golden_hour": "🌇",
    "stk_jungle_leaf": "🌴", "stk_cute_zombie": "🧟", "stk_fireworks": "🎆", "stk_new_year_2026": "🎊",
    "stk_harry_potter": "🧙", "stk_minecraft": "🧱", "stk_fire_flame": "🔥", "stk_giant_spider": "🕷️",
    "stk_ocean_underwater": "🐠", "stk_ufo_alien": "🛸", "stk_dio_pm2": "🔮", "stk_dio_looksmaxing": "😎",
    "stk_dio_influencer": "🤳", "stk_dio_toothless": "😁", "stk_dio_orange_wig": "👩‍🦰", "stk_dio_bye_brows": "🤨",
    "stk_dio_braces": "😬", "stk_dio_tatted": "🐉", "stk_dio_bearded": "🧔", "stk_dio_buns": "🍡",
    "stk_dio_mohawk": "🤘", "stk_dio_bob": "💇", "stk_dio_bowling_ball": "🎳", "stk_dio_bleached_hair": "👱",
    "stk_dio_princess": "👸", "stk_dio_cash": "💸", "stk_dio_slimed": "🟢", "stk_dio_happy_birthday": "🎂",
    "disco_lights": "🪩", "stk_dio_flower_crown": "🌼", "stk_dio_cutesy": "🥰", "stk_dio_sticker_face": "🤪",
    "stk_dio_love_bug": "🐞", "stk_dio_cowboy": "🤠", "stk_dio_giraffe": "🦒", "stk_dio_wedding": "💍",
    "stk_dio_clown": "🤡", "stk_dio_sweat_hearts": "💕", "stk_dio_bearded_holiday": "🎅", "stk_dio_frosty": "⛄",
    "stk_dio_elf": "🧝", "stk_dio_santa": "🎅", "stk_dio_easter_bunny": "🐰", "stk_dio_leprechaun": "☘️",
    "stk_dio_easter_chick": "🐣", "stk_dio_lucky_face": "🍀",
    # NawStore originals
    "nws_film_vintage": "🎞️", "nws_bw_noir": "🎬", "nws_pencil_sketch": "✏️", "nws_neon_glow": "💜",
    "nws_snow_fall": "❄️", "nws_ao_dai": "👘", "nws_non_la": "👒", "nws_tet_lixi": "🧧",
    "nws_christmas_sweater": "🧶", "nws_cat_buddy": "🐱", "nws_anime_style": "🌸",
    # Camera filters
    "nws_cam_disposable": "📸", "nws_cam_ccd": "📷", "nws_cam_digicam": "📱", "nws_cam_retro70": "🕺",
    "nws_cam_polaroid": "🖼️", "nws_cam_film_warm": "🌅", "nws_cam_film_green": "🌿", "nws_cam_cinematic": "🎥",
    "nws_cam_sepia": "📜", "nws_cam_vhs": "📼", "nws_cam_lomo": "🔆", "nws_cam_cross": "🌈",
    "nws_cam_pastel": "🍬", "nws_cam_matte": "🌫️", "nws_cam_bright": "☀️", "nws_cam_moody": "🌒",
    "nws_cam_infrared": "🌺", "nws_cam_nightflash": "⚡",
    # Studio AI
    "nws_st_portrait": "🧑‍🎨", "nws_st_clay": "🧸", "nws_st_oil": "🖌️", "nws_st_3d_toon": "🎠",
    "nws_st_chibi": "🍥", "nws_st_popart": "💥", "nws_st_ukiyoe": "🌊", "nws_st_figurine": "🗿",
    "nws_st_plush": "🧶", "nws_st_papercut": "✂️", "nws_st_sticker": "🏷️", "nws_st_korean_profile": "💫",
    "nws_st_yearbook": "🎓", "nws_st_bw_studio": "🖤", "nws_st_renaissance": "🖼️", "nws_st_ink": "🖋️",
    # Pets
    "nws_pet_puppy": "🐶", "nws_pet_kitten_arms": "🐈", "nws_pet_bunny": "🐇", "nws_pet_hamster": "🐹",
    "nws_pet_teddy": "🧸", "nws_pet_corgi": "🐕", "nws_pet_shiba": "🦊", "nws_pet_golden": "🦮",
    "nws_pet_parrot": "🦜", "nws_pet_duckling": "🐥", "nws_pet_panda": "🐼", "nws_pet_hedgehog": "🦔",
    "nws_pet_fox": "🦊", "nws_pet_penguin": "🐧",
    # Scenes
    "nws_sc_supercar": "🏎️", "nws_sc_jet": "🛩️", "nws_sc_paris": "🗼", "nws_sc_tokyo": "🌃",
    "nws_sc_seoul": "🏙️", "nws_sc_beach": "🏝️", "nws_sc_snow_mountain": "🏔️", "nws_sc_sunset": "🌅",
    "nws_sc_halong": "⛵", "nws_sc_hoian": "🏮", "nws_sc_dalat": "🌲", "nws_sc_newyork": "🗽",
    "nws_sc_santorini": "🏛️", "nws_sc_sakura": "🌸", "nws_sc_desert": "🐫", "nws_sc_swiss": "🚠",
    "nws_sc_venice": "🛶", "nws_sc_yacht": "🛥️", "nws_sc_sunflower": "🌻", "nws_sc_lavender": "💐",
    "nws_sc_saigon": "🛵", "nws_sc_aurora": "🌌",
    # Art
    "nws_art_flowers": "🌷", "nws_art_pastel_dream": "🦄", "nws_art_comic": "💬", "nws_art_fantasy": "🐉",
    "nws_art_galaxy": "🌌", "nws_art_butterfly": "🦋", "nws_art_cherry_rain": "🌸", "nws_art_stained": "🪟",
    "nws_art_mosaic": "🧩", "nws_art_starry": "🌠", "nws_art_bokeh": "✨", "nws_art_rainbow": "🌈",
    "nws_art_gold_glitter": "🌟", "nws_art_double": "👥",
    # Looks
    "nws_look_glasses": "👓", "nws_look_sunglasses": "🕶️", "nws_look_wavy_hair": "💁‍♀️", "nws_look_pink_hair": "🎀",
    "nws_look_hanbok": "👘", "nws_look_suit": "🤵", "nws_look_pearls": "🦪", "nws_look_beret": "👒",
    "nws_look_hoodie": "🧥", "nws_look_flower_crown": "💮",
    # Bói Toán / Giải Bài Tập
    "nws_boi_dode": "🎲", "nws_boi_nenky": "📜", "nws_boi_tinhduyen": "💘", "nws_boi_vutru": "🌌",
    "nws_boi_que": "🏮", "nws_giai_bai": "📝",
    "nws_boi_tarot": "🃏", "nws_boi_cung": "♏", "nws_boi_tienbac": "💰", "nws_boi_kieptruoc": "⏳",
    "nws_boi_tuonglai": "🔮", "nws_boi_nguoiyeu": "💑", "nws_boi_thicu": "🎓", "nws_boi_angi": "🍜",
    "nws_boi_convat": "🐾", "nws_boi_crush": "😳", "nws_boi_cokhong": "🎱", "nws_boi_nangluong": "🔋",
}

_font = None


def render(emoji: str, px: int) -> Image.Image:
    """Emoji as an RGBA image, px wide (Noto bitmaps are 136x128 at size 109)."""
    global _font
    if _font is None:
        _font = ImageFont.truetype(FONT, 109)
    canvas = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(canvas).text((80, 80), emoji, font=_font, embedded_color=True, anchor="mm")
    box = canvas.getbbox()
    if not box:
        raise ValueError("emoji not in font: %r" % emoji)
    g = canvas.crop(box)
    scale = px / max(g.size)
    return g.resize((max(1, round(g.width * scale)), max(1, round(g.height * scale))), Image.LANCZOS)


def make_emoji_icon(path: Path, emoji: str) -> None:
    size = 240
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    g = render(emoji, 196)
    img.alpha_composite(g, ((size - g.width) // 2, (size - g.height) // 2))
    img.save(path, format="PNG", optimize=True)


def emoji_for(fid: str, name: str = "") -> str:
    if fid in EMOJI:
        return EMOJI[fid]
    for prefix, e in (("nws_cam_", "📷"), ("nws_pet_", "🐾"), ("nws_sc_", "🌍"), ("nws_art_", "🎨"),
                      ("nws_st_", "✨"), ("nws_look_", "💄")):
        if fid.startswith(prefix):
            return e
    return "✨"
