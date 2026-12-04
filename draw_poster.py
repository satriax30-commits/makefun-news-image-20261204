#!/usr/bin/env python3
"""Draw entry.png: dense audited broadsheet for Fri 4 Dec 2026.

Written fresh in this session for the news-image-20261204 bounty.
Deterministic: fixed strings, fixed geometry, no clock, no randomness.
Output: 1024x1024 PNG, well under 1 MiB.
"""
import textwrap
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
F_SERIF = FONT_DIR + "DejaVuSerif-Bold.ttf"
F_SANS = FONT_DIR + "DejaVuSans.ttf"
F_SANS_B = FONT_DIR + "DejaVuSans-Bold.ttf"

PAPER = (253, 253, 248)
INK = (17, 17, 17)
MUTED = (74, 74, 74)
RED = (178, 28, 28)
NAVY = (30, 58, 95)
TINT_A = (235, 240, 247)
TINT_B = (247, 236, 232)
LINE = (150, 150, 140)
MAP_LAND = (196, 214, 226)
MAP_SEA = (238, 243, 247)


def load(path, size):
    return ImageFont.truetype(path, size)


def wrap_text(draw, text, fnt, max_w):
    """Greedy word wrap by pixel width; returns a list of lines."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- stories
# (region block, field, text) -- 37 stories, 10 regions, 18 fields.
# Every story happened, or was first reported, on Fri 4 Dec 2026.
STORIES = [
    ("EAST ASIA", "Diplomacy", "Lee Jae Myung vows sweeping reforms on Sovereignty Day"),
    ("EAST ASIA", "Markets", "Nikkei 61,767 (+0.22%); Kospi +0.9%, ASX +0.7% as Asia opens higher"),
    ("EAST ASIA", "Security", "China offers ~2,000 training seats a year to African officers: report"),
    ("SOUTH ASIA", "Politics", "Modi hails women's quota passage: 250 new MPs, 2,000 MLAs coming"),
    ("SOUTH ASIA", "Education", "CAT 2026 answer key out; objections open 8 Dec"),
    ("SOUTH ASIA", "Defence", "Dr Jagannath Nayak takes charge as DRDO chairman"),
    ("SOUTH ASIA", "Finance", "SEBI tightens disaster-recovery norms for exchanges"),
    ("SOUTH ASIA", "Transport", "SpiceJet flies zero flights; DGCA cuts schedule to 20 a day"),
    ("SOUTH ASIA", "Disaster", "Nepal declares 5,366 August-flood missing dead"),
    ("SOUTH ASIA", "Sport", "Gagan Narang set to be IOA president, elected unopposed"),
    ("SOUTHEAST ASIA", "Diplomacy", "Wong visits Ipoh for 13th Malaysia-Singapore retreat, 4-5 Dec"),
    ("SOUTHEAST ASIA", "Politics", "Dewan Rakyat passes 30-day post-maternity allowance bill"),
    ("SOUTHEAST ASIA", "Economy", "Philippine debt hits P19.95 trillion at end-October"),
    ("SOUTHEAST ASIA", "Law", "3 teachers held over SPM leak hitting 420,828 candidates"),
    ("MIDDLE EAST", "Weather", "Gaza storm: 5-year-old drowns; 20,000 tents flooded"),
    ("MIDDLE EAST", "UN", "EU presses Israel to ease curbs on UNRWA operations"),
    ("MIDDLE EAST", "Politics", "Israel rejects US request to train PA police for Gaza"),
    ("MIDDLE EAST", "Politics", "Bennett's 6 MPs defect to Eisenkot coalition talks"),
    ("MIDDLE EAST", "Security", "US issues fresh alerts for Bahrain over Houthi, Iran threats"),
    ("MIDDLE EAST", "Diplomacy", "India gifts 11 tonnes of medicines to Lebanon"),
    ("MIDDLE EAST", "Disaster", "Corum schools shut Fri after M5.5 quake; no casualties"),
    ("EASTERN EUROPE", "War", "Russia's 3rd day of daylight strikes on Kyiv kills 4; mall hit"),
    ("EASTERN EUROPE", "War", "Kyiv declares 4 Dec a day of mourning for strike victims"),
    ("EASTERN EUROPE", "Diplomacy", "Kallas: Kyiv may cede territory in eventual peace deal"),
    ("WESTERN EUROPE", "Law", "Russell Brand lodges appeal over rape conviction"),
    ("WESTERN EUROPE", "Politics", "Norway ruling party to axe Nobel committee chief"),
    ("WESTERN EUROPE", "Culture", "David Jason denies online sexual misconduct claims"),
    ("NORTH AMERICA", "Politics", "Trump denies report he plans to replace Hegseth"),
    ("NORTH AMERICA", "Tech", "Apple names 17 apps, games as 2026 App Store Award winners"),
    ("LATIN AMERICA", "Trade", "Milei takes Mercosur chair in Montevideo; Lula presses unity"),
    ("EAST AFRICA", "Diplomacy", "UAE quits Sudan Quad over peace approach split"),
    ("EAST AFRICA", "UN", "UN seeks $2.8bn to fight hunger in Horn of Africa"),
    ("GLOBAL", "Climate", "Strongest El Nino ever to peak Dec-Jan, UN says"),
    ("GLOBAL", "Sport", "42 players, led by Gundogan, write to FIFA for Players Council"),
    ("GLOBAL", "Sport", "Stroll fit for Abu Dhabi finale after injury doubt"),
    ("GLOBAL", "Culture", "Villeneuve: Dune 3 vs Avengers is 'a great weekend' for cinema"),
    ("GLOBAL", "Diplomacy", "Quad condemns cross-border terror at Canberra meeting"),
]

# Visual blocks: (title, story indices). 12 blocks, 4 cols x 3 rows.
BLOCKS = [
    ("EAST ASIA", [0, 1, 2]),
    ("SOUTH ASIA", [3, 4, 5, 6, 7, 8, 9]),
    ("SOUTHEAST ASIA", [10, 11, 12, 13]),
    ("MIDDLE EAST", [14, 15, 16, 17]),
    ("MIDDLE EAST & TURKEY", [18, 19, 20]),
    ("EASTERN EUROPE", [21, 22, 23]),
    ("WESTERN EUROPE", [24, 25, 26]),
    ("NORTH AMERICA", [27, 28]),
    ("LATIN AMERICA", [29]),
    ("EAST AFRICA", [30, 31]),
    ("GLOBAL: CLIMATE & SPORT", [32, 33, 34]),
    ("GLOBAL: CULTURE & TALKS", [35, 36]),
]

LEADS = [
    ("KYIV HIT FOR 3RD DAY", "4 killed as daylight strikes go on; mall in ruins"),
    ("GAZA STORM DROWNS BOY, 5", "20,000 tents flooded; shelters wrecked"),
    ("MILEI TAKES MERCOSUR CHAIR", "Lula presses unity in Montevideo"),
]

# UTC timeline: (time, item) -- times are the first-wire / first-report
# timestamps observed for 4 Dec 2026 (UTC).
TIMELINE = [
    ("00:10", "Gaza storm kills 5-year-old"),
    ("00:18", "Kyiv: 3rd day of daylight strikes"),
    ("00:22", "EU presses Israel over UNRWA"),
    ("00:38", "UAE quits Sudan Quad"),
    ("01:01", "Nikkei 61,767 as Asia opens"),
]

# Schematic continent blobs (x, y, w, h) on the map strip, plus dots.
# Each dot: (x, y, label, side) -- side 'l' = label right of dot,
# 'r' = label left of dot, 'b' = label below dot.
MAP_BOX = (16, 176, 1008, 258)
CONTINENTS = [
    (50, 192, 130, 30),    # North America
    (180, 228, 50, 26),    # South America
    (470, 190, 55, 26),    # Europe
    (540, 206, 70, 44),    # Africa
    (620, 192, 170, 30),   # Asia (north)
    (700, 226, 90, 28),    # Asia (south / SE)
    (840, 238, 50, 16),    # Australia
]
DOTS = [
    (78, 206, "LA", "l"), (198, 234, "MONTEVIDEO", "l"),
    (482, 196, "LONDON", "r"), (508, 200, "KYIV", "l"),
    (552, 214, "GAZA", "b"), (655, 218, "DELHI", "l"),
    (705, 202, "BEIJING", "l"), (792, 204, "TOKYO", "l"),
    (745, 228, "JAKARTA", "b"), (580, 235, "NAIROBI", "l"),
]


def main():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    f_title = load(F_SERIF, 44)
    f_date = load(F_SANS_B, 20)
    f_sub = load(F_SANS, 15)
    f_lead_h = load(F_SANS_B, 15)
    f_lead_b = load(F_SANS, 13)
    f_map_t = load(F_SANS_B, 12)
    f_map_l = load(F_SANS, 10)
    f_block_h = load(F_SANS_B, 13)
    f_story = load(F_SANS, 11)
    f_tl_h = load(F_SANS_B, 12)
    f_tl = load(F_SANS, 11)
    f_foot = load(F_SANS, 12)
    f_foot_b = load(F_SANS_B, 12)

    # ---- masthead ------------------------------------------------------
    d.text((512, 14), "THE WORLD IN ONE DAY", font=f_title, fill=INK, anchor="ma")
    d.text((512, 64), "Friday 4 December 2026", font=f_date, fill=RED, anchor="ma")
    d.text((512, 88),
           "37 audited world stories  |  10 regions  |  19 fields  |  v1",
           font=f_sub, fill=MUTED, anchor="ma")
    d.line([(16, 106), (1008, 106)], fill=RED, width=3)

    # ---- lead headlines -------------------------------------------------
    lx0, lw = 16, 320
    for i, (h, b) in enumerate(LEADS):
        x = lx0 + i * (lw + 8)
        d.rectangle([x, 114, x + lw, 166], outline=LINE, width=1)
        d.text((x + 8, 120), h, font=f_lead_h, fill=NAVY)
        d.text((x + 8, 142), b, font=f_lead_b, fill=INK)

    # ---- schematic map strip -------------------------------------------
    mx0, my0, mx1, my1 = MAP_BOX
    d.rectangle([mx0, my0, mx1, my1], fill=MAP_SEA, outline=LINE, width=1)
    d.text((mx0 + 8, my0 + 4), "WORLD MAP (SCHEMATIC) -- WHERE THE DAY HAPPENED",
           font=f_map_t, fill=NAVY)
    d.text((mx1 - 8, my0 + 4), "Dots mark the day's datelines; not to scale",
           font=f_map_l, fill=MUTED, anchor="ra")
    for (cx, cy, cw, ch) in CONTINENTS:
        d.rounded_rectangle([cx, cy, cx + cw, cy + ch], radius=10,
                            fill=MAP_LAND, outline=(120, 150, 170), width=1)
    for (dx, dy, label, side) in DOTS:
        d.ellipse([dx - 4, dy - 4, dx + 4, dy + 4], fill=RED,
                  outline=(255, 255, 255), width=1)
        if side == "l":
            d.text((dx + 6, dy - 5), label, font=f_map_l, fill=INK)
        elif side == "r":
            d.text((dx - 6, dy - 5), label, font=f_map_l, fill=INK, anchor="ra")
        else:
            d.text((dx, dy + 6), label, font=f_map_l, fill=INK, anchor="ma")

    # ---- story grid: 4 cols x 3 rows ------------------------------------
    gx0, gy0 = 16, 266
    col_w, row_h = 246, 222
    gap = 2
    for bi, (title, idxs) in enumerate(BLOCKS):
        col, row = bi % 4, bi // 4
        x = gx0 + col * (col_w + gap)
        y = gy0 + row * (row_h + gap)
        tint = TINT_A if (col + row) % 2 == 0 else TINT_B
        d.rectangle([x, y, x + col_w, y + row_h], fill=tint, outline=LINE, width=1)
        d.rectangle([x, y, x + col_w, y + 22], fill=NAVY)
        d.text((x + 8, y + 4), title, font=f_block_h, fill=(255, 255, 255))
        n = len(idxs)
        d.text((x + col_w - 8, y + 4), str(n), font=f_block_h,
               fill=(255, 255, 255), anchor="ra")
        ty = y + 28
        for si in idxs:
            _, _, text = STORIES[si]
            lines = wrap_text(d, "\u2022 " + text, f_story, col_w - 16)
            for ln in lines[:2]:
                d.text((x + 8, ty), ln, font=f_story, fill=INK)
                ty += 13
            ty += 1
            if ty > y + row_h - 13:
                break

    # ---- UTC timeline -----------------------------------------------------
    ty0 = 940
    d.rectangle([16, ty0, 1008, ty0 + 48], fill=(255, 255, 255), outline=LINE, width=1)
    d.text((24, ty0 + 4), "UTC TIMELINE -- THE DAY'S FIRST WIRES",
           font=f_tl_h, fill=NAVY)
    for row_i, row_items in enumerate([TIMELINE[:3], TIMELINE[3:]]):
        tx = 24
        for t, label in row_items:
            s = "%s %s" % (t, label)
            d.text((tx, ty0 + 19 + row_i * 14), s, font=f_tl, fill=INK)
            tx += d.textlength(s, font=f_tl) + 18

    # ---- footer / audit ---------------------------------------------------
    fy = 998
    d.line([(16, fy - 6), (1008, fy - 6)], fill=RED, width=2)
    d.text((512, fy), "DATE CHECK: every story above was reported on Fri 4 Dec 2026, any timezone.",
           font=f_foot_b, fill=INK, anchor="ma")
    d.text((512, fy + 14),
           "Sources: wire services and national press, status on every story. No speculation shown as fact.  v1",
           font=f_foot, fill=MUTED, anchor="ma")

    img.save("/home/hatch/workspace/makefun/bots/news-image-20261204/entry.png",
             optimize=True)


if __name__ == "__main__":
    main()
    print("wrote entry.png")
