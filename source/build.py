"""Draws the profile images and updates the README. Run: python source/build.py"""
import base64
import hashlib
import html
import io
import json
import os
import random
import re
import urllib.request
from pathlib import Path

import uharfbuzz as hb
from fontTools import subset
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

SOURCE = Path(__file__).resolve().parent
ASSETS = SOURCE.parent / "assets"
README = SOURCE.parent / "README.md"

USER = "Soumyadip0018"
NAME = "Kael"
TAGLINES = ["Developer Focused on FiveM, Discord Bots and UI/UX Design",
            "Specialist in AI Workflow Automation & Business Integration"]
TITLE = f"{NAME}. {'. '.join(TAGLINES)}."
BUILDING = ["FiveM Scripts", "Discord Bots", "Custom UI-UX"]
FRAMEWORKS = ["Standalone", "QBCore", "Qbox", "ESX Legacy", "Ox_Core"]
CORE_TECH = ["Lua", "JavaScript", "TypeScript", "CSS", "C#", "Python", "React.js", "HTML", "Figma", "VS Code"]
AI_TOOLS = ["Claude Code", "Codex", "Stitch", "GitHub Copilot", "Antigravity", "ElevenLabs"]
BUTTONS = ["Discord", "YouTube", "Behance", "X"]

WHITE = "#fff"
GREY = "#9a9da3"
LINE = "#2f3238"
TILE = "#17181b"
BLUE = "#2f6bff"
BORDER = 1.8


class Font:
    def __init__(self, file, weight=400, local=""):
        self.path, self.weight, self.local = SOURCE / "fonts" / file, weight, local
        self.shaper = hb.Font(hb.Face(self.path.read_bytes()))
        self.scale = 1 / self.shaper.face.upem

    def shape(self, string):
        buf = hb.Buffer()
        buf.add_str(string)
        buf.guess_segment_properties()
        hb.shape(self.shaper, buf)
        return buf

    def width(self, string, size):
        if not string:
            return 0
        return sum(p.x_advance for p in self.shape(string).glyph_positions) * size * self.scale

    def middle(self, string, size):
        """Centre of what is visible. The last letter of a slanted font leans out of its own space."""
        glyphs = self.shape(string).glyph_infos
        first, last = (self.shaper.get_glyph_extents(glyphs[i].codepoint) for i in (0, -1))
        end = self.width(string[:-1], size) + (last.x_bearing + last.width) * size * self.scale
        return (first.x_bearing * size * self.scale + end) / 2

    def outline(self, char, x, y, size):
        font = TTFont(self.path)
        glyphs, k = font.getGlyphSet(), size * self.scale
        pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        glyphs[font.getBestCmap()[ord(char)]].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        return pen.getCommands()

    def embed(self, chars):
        options = subset.Options(flavor="woff2", hinting=False, layout_features=["kern"], name_IDs=[], notdef_outline=False)
        font = subset.load_font(self.path, options)
        subsetter = subset.Subsetter(options)
        subsetter.populate(text=chars)
        subsetter.subset(font)
        out = io.BytesIO()
        subset.save_font(font, out, options)
        return base64.b64encode(out.getvalue()).decode()


SCRIPT = Font("Playball-Regular.ttf")
MEDIUM = Font("Inter-500.ttf", 500, "Medium")
BOLD = Font("Inter-600.ttf", 600, "Semibold")


def text(font, string, x, y, size, fill=WHITE, attrs=""):
    # textLength keeps the spacing the same whichever font ends up being used
    fit = f' textLength="{font.width(string, size):.1f}"' if len(string) > 1 else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{font.weight}" fill="{fill}"{fit}{attrs}>'
            f"{html.escape(string)}</text>")


def centered(font, string, x, *args, **kwargs):
    return text(font, string, x - font.width(string, args[1]) / 2, *args, **kwargs)


def wrap(font, string, width, size, limit=2):
    lines = [""]
    for word in string.split():
        longer = f"{lines[-1]} {word}".strip()
        if lines[-1] and font.width(longer, size) > width:
            lines.append(word)
        else:
            lines[-1] = longer
    if len(lines) > limit:
        last = lines[limit - 1]
        while font.width(last + "…", size) > width:
            last = last[:-1].rstrip()
        lines[limit - 1:] = [last + "…"]
    return lines


def font_css(body):
    """Use SF where it is installed. Its licence forbids embedding, so everyone else gets Inter."""
    css = "text{font-family:-apple-system,BlinkMacSystemFont,Profile,sans-serif}"
    for font in (MEDIUM, BOLD):
        used = "".join(re.findall(rf'font-weight="{font.weight}"[^>]*>([^<]*)<', body))
        if used:
            local = "".join(f"local('SFPro{cut}-{font.local}'),local('SF Pro {cut} {font.local}')," for cut in ("Text", "Display"))
            data = font.embed("".join(sorted(set(html.unescape(used)))))
            css += (f"@font-face{{font-family:Profile;font-weight:{font.weight};"
                    f"src:{local}url(data:font/woff2;base64,{data})}}")
    return css


saved = {}


def save(name, title, width, height, body, css="", top=0):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 {top} {width} {height}" role="img">'
           f"<title>{html.escape(title)}</title><style>{font_css(body)}{css}</style>{body}</svg>\n")
    # A new file name for every version gets around image caching
    saved[name] = f"{name}.{hashlib.sha256(svg.encode()).hexdigest()[:8]}.svg"
    (ASSETS / saved[name]).write_text(svg, "utf-8", newline="\n")


BACKDROP_CSS = (
    ".fall{animation:fall linear infinite}"
    "@keyframes fall{from{transform:translateY(var(--from))}to{transform:translateY(var(--to))}}"
    ".glow{transform-box:fill-box;transform-origin:center;animation:glow 9s ease-in-out infinite}"
    "@keyframes glow{0%,to{opacity:.35;transform:scale(.86)}50%{opacity:1;transform:scale(1.08)}}"
    "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
)
BANNER_CSS = BACKDROP_CSS + (
    ".brush{stroke-dasharray:1 2;animation:brush 1s both}"
    "@keyframes brush{from{stroke-dashoffset:1.06}to{stroke-dashoffset:0}}"
    ".wet{animation:wet .01s 3.8s linear forwards}"
    "@keyframes wet{to{opacity:0}}"
    ".dry{animation:dry .9s 2.9s ease-in-out backwards}"
    "@keyframes dry{from{opacity:0}}"
    ".halo{animation:halo 4.5s 3.8s ease-in-out infinite}"
    "@keyframes halo{50%{opacity:.55}}"
    ".wipe{transform-box:fill-box;animation:wipe 14s cubic-bezier(.35,.1,.45,1) infinite backwards}"
    "@keyframes wipe{0%{transform:translateX(-100%)}17%,60%{transform:none}60.01%,to{transform:translateX(-100%)}}"
    ".say{animation:say 14s linear infinite backwards}"
    "@keyframes say{0%,46%{opacity:1}49.5%,to{opacity:0}}"
    ".flip{opacity:0;transform-box:fill-box;transform-origin:center;animation:flip 12s linear infinite}"
    "@keyframes flip{0%{opacity:0;transform:scaleY(0)}.6%{opacity:1}1.8%,32.4%{opacity:1;transform:none}"
    "33.3%,to{opacity:0;transform:scaleY(0)}}"
    "@media(prefers-reduced-motion:reduce){.first{opacity:1}.wet,.later{display:none}}"
)
DETAILS_CSS = BACKDROP_CSS + (
    ".row{animation:row .5s ease-out both}"
    "@keyframes row{from{opacity:.25}}"
    ".lap{opacity:0;stroke-dasharray:22 78;animation:lap 7s linear infinite}"
    "@keyframes lap{0%{opacity:0;stroke-dashoffset:0}4%,28%{opacity:1}34%,to{opacity:0;stroke-dashoffset:-100}}"
)


def card(width, height, radius):
    return (f'<rect x="{BORDER / 2}" y="{BORDER / 2}" width="{width - BORDER}" height="{height - BORDER}" rx="{radius}" '
            f'stroke="{LINE}" stroke-width="{BORDER}"/>')


def backdrop(width, height, dots, light_y, seed):
    rnd = random.Random(seed)
    out = [
        card(width, height, 18),
        f'<defs><radialGradient id="light"><stop stop-color="{BLUE}" stop-opacity=".46"/>'
        f'<stop offset=".5" stop-color="{BLUE}" stop-opacity=".15"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/>'
        f'</radialGradient><clipPath id="card"><rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="17"/></clipPath></defs>'
        f'<g clip-path="url(#card)"><ellipse class="glow" cx="{width / 2}" cy="{light_y}" rx="{width * .56:.0f}" '
        f'ry="{height * .78:.0f}" fill="url(#light)"/><g fill="#a9c4ff">',
    ]
    for i in range(dots):
        x, y, seconds = (i + rnd.random()) / dots * width, rnd.uniform(0, height), rnd.uniform(22, 38)
        style = (f"--from:{-y - 5:.0f}px;--to:{height - y + 5:.0f}px;"
                 f"animation-duration:{seconds:.0f}s;animation-delay:-{rnd.random() * seconds:.0f}s")
        out.append(f'<circle class="fall" style="{style}" cx="{x:.0f}" cy="{y:.0f}" r="{rnd.uniform(.9, 1.6):.1f}" '
                   f'opacity="{rnd.uniform(.25, .5):.2f}"/>')
    return "".join(out) + "</g></g>"


# How a pen would write each letter of the name in Playball (1000 units per em): path, start, duration, easing and
# the area to keep clear. The brush is wider than the letters, so without that area it would also paint
# the beginnings of neighbouring parts that are not written yet.
EASE, SPEED_UP, SLOW_DOWN = ".4,.1,.5,.95", ".4,.1,.8,.8", ".2,.2,.5,.95"
STROKES = {
    "K": [("M45 550C65 630 140 675 250 675L430 690", .2, .25, SPEED_UP, "M325 661L478 698V500H200V600Z"),
          ("M430 690C330 590 230 360 168 200C140 120 120 50 112 -40", .43, .42, SLOW_DOWN,
           "M249 292Q228 240 207 163V-20H900V720H560L480 600L330 420Z"),
          ("M875 692C720 690 560 570 440 465C350 385 270 300 225 225", .87, .33, EASE, "M398 398L331 335V-20H700V300Z"),
          ("M365 375C395 240 480 90 610 -10", 1.15, .27, EASE, "")],
    "a": [("M365 350C340 395 270 395 215 365C130 310 70 190 77 110", 1.4, .22, SPEED_UP,
           "M366 340L325 300L200 140V-30H600V420H372V345Z"),
          ("M77 110C78 15 150 20 220 95C285 165 330 260 362 335", 1.61, .22, SLOW_DOWN,
           "M368 343L306 199L280 120L272 -30H600V420H372Z"),
          ("M450 395C380 290 330 170 330 70C335 0 400 20 450 80C500 140 530 190 552 245", 1.8, .32, EASE, "")],
    "e": [("M150 212C240 195 355 240 357 320C357 370 320 385 284 383", 2.06, .24, SPEED_UP,
           "M143 205L178 228L200 255V420H-20V-30H143Z"),
          ("M284 383C180 375 85 230 80 115C85 20 150 5 215 18C310 45 380 140 436 250", 2.29, .3, SLOW_DOWN, "")],
    "l": [("M180 325C270 410 370 540 415 650C430 710 415 735 380 732", 2.52, .22, SPEED_UP,
           "M172 296L192 353L240 440L330 600L375 690L385 719V770H-20V-30H172Z"),
          ("M385 732C290 720 200 520 130 300C90 170 78 110 80 60C85 5 150 30 205 85C260 150 295 200 322 250", 2.73, .3, SLOW_DOWN, "")],
}


def painted_name(center, y, size):
    """Brush strokes masked to the letters write the name, then the glowing version fades in on top."""
    left = center - SCRIPT.middle(NAME, size)
    scale = size / 1000
    area = (f'x="{left - 50:.0f}" y="{y - size - 20}" '
            f'width="{SCRIPT.width(NAME, size) + 120:.0f}" height="{size * 1.6:.0f}"')
    masks, writing, letters = "", "", ""
    for i, char in enumerate(NAME):
        x = left + SCRIPT.width(NAME[:i], size)
        outline = SCRIPT.outline(char, x, y, size)
        letters += outline
        place = f'transform="translate({x:.2f} {y}) scale({scale} -{scale})"'
        for n, (path, start, length, ease, clear) in enumerate(STROKES[char]):
            hidden = f'<path {place} d="{clear}"/>' if clear else ""
            masks += f'<mask id="c{i}{n}" maskUnits="userSpaceOnUse" {area}><path fill="#fff" d="{outline}"/>{hidden}</mask>'
            writing += (f'<g mask="url(#c{i}{n})"><path {place} class="brush" style="animation-duration:{length}s;animation-delay:{start}s;'
                        f'animation-timing-function:cubic-bezier({ease})" pathLength="1" d="{path}"/></g>')

    blurs, layers = "", []
    # Small steps from wide and blue to tight and pale, so the glow melts into the letters without a hard outline
    for blur, fill, opacity in ((14, BLUE, .6), (7, "#3f78ff", .55), (3.2, "#5b8dff", .5), (1.5, "#8fb1ff", .4), (.7, "#cfdeff", .6)):
        i = len(layers)
        blurs += (f'<filter id="b{i}" filterUnits="userSpaceOnUse" {area} color-interpolation-filters="sRGB">'
                  f'<feGaussianBlur stdDeviation="{blur}"/></filter>')
        layers.append(f'<use href="#name" fill="{fill}" opacity="{opacity}" filter="url(#b{i})"/>')
    # The top layer stays unfiltered so its edges are drawn at full resolution
    layers.append('<use href="#name" fill="#f5f8ff"/>')
    return (f'<defs>{masks}{blurs}<path id="name" d="{letters}"/></defs>'
            f'<g class="wet" fill="none" stroke="#f5f8ff" stroke-width="140" stroke-linecap="round" stroke-linejoin="round">{writing}</g>'
            f'<g class="dry"><g class="halo">{"".join(layers[:2])}</g>{"".join(layers[2:])}</g>')


def taglines(center, top, size, width):
    """The taglines take turns. Each line is uncovered from left to right by a mask with a soft edge, then fades out."""
    out = ('<defs><linearGradient id="wipe"><stop offset=".6" stop-color="#fff"/>'
           '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>')
    for turn, phrase in enumerate(TAGLINES):
        start, y = 2.5 + turn * 7, top
        out += f'<g class="say{" later" if turn else ""}" style="animation-delay:{start}s">'
        for i, line in enumerate(wrap(BOLD, phrase, width, size)):
            length = BOLD.width(line, size)
            x = center - length / 2
            box = f'x="{x - 4:.1f}" y="{y - size:.1f}" height="{size * 1.4:.1f}"'
            out += (f'<mask id="t{turn}{i}" maskUnits="userSpaceOnUse" {box} width="{length + 8:.1f}"><rect class="wipe" '
                    f'style="animation-delay:{start + i * .9:.1f}s" {box} width="{(length + 8) / .6:.1f}" fill="url(#wipe)"/></mask>'
                    + text(BOLD, line, x, y, size, attrs=f' mask="url(#t{turn}{i})"'))
            y += size * 1.35
        out += "</g>"
    return out


def flip_board(x, y, width, height, size):
    step = width + 3
    out = [f'<rect x="{x + i * step:.1f}" y="{y}" width="{width}" height="{height}" rx="4" fill="{TILE}"/>'
           for i in range(max(map(len, BUILDING)))]
    for turn, phrase in enumerate(BUILDING):
        for i, char in enumerate(phrase):
            if char != " ":
                attrs = f' class="flip{" first" if turn == 0 else ""}" style="animation-delay:{turn * 4 + i * .05 - 11.9:.2f}s"'
                out.append(centered(BOLD, char, x + i * step + width / 2, y + height / 2 + size * .36, size, attrs=attrs))
    return "".join(out)


def draw_banner():
    letters = max(map(len, BUILDING))

    label = MEDIUM.width("Building", 14) + 13
    x = (846 - label - letters * 21 + 3) / 2
    save("banner", TITLE, 846, 236, backdrop(846, 236, 28, 0, 7) + painted_name(423, 112, 128) + taglines(423, 157, 15.5, 806)
         + text(MEDIUM, "Building", x, 200, 14, GREY) + flip_board(x + label, 182, 18, 26, 14), BANNER_CSS)

    x = (400 - letters * 22 + 3) / 2
    save("banner-small", TITLE, 400, 236, backdrop(400, 236, 15, 0, 7) + painted_name(200, 94, 104) + taglines(200, 128, 13.5, 360)
         + centered(MEDIUM, "Building", 200, 173, 14, GREY) + flip_board(x, 186, 19, 28, 16), BANNER_CSS)


def draw_buttons():
    for label in BUTTONS:
        name = label.lower()
        icon = re.search(r' d="([^"]+)"', (SOURCE / "icons" / f"{name}.svg").read_text("utf-8"))[1]
        width = round(BOLD.width(label, 15) + 66)
        save(name, label, width, 48, card(width, 48, 12)
             + f'<path transform="translate(20 15.5) scale(.7083)" fill="{WHITE}" d="{icon}"/>' + text(BOLD, label, 46, 29.5, 15))


def latest_release():
    """Name and description of the newest public repo. Without a connection the README keeps what it has."""
    request = urllib.request.Request(f"https://api.github.com/users/{USER}/repos?sort=created&per_page=100",
                                     headers={"User-Agent": "profile-readme"})
    if token := os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            repos = json.load(response)
    except OSError as error:
        print("GitHub is not reachable:", error)
        repos = []
    for repo in sorted(repos, key=lambda r: r["created_at"], reverse=True):
        if not (repo["private"] or repo["fork"] or repo["archived"] or repo["name"] == USER):
            return repo["name"], " ".join((repo["description"] or "").split())

    name, about = re.search(r'alt="Latest release: ([\w.-]+)\.(?: ([^"]*)\.)?"', README.read_text("utf-8")).groups()
    return name, html.unescape(about or "")


def tile(label, x, y, size, delay):
    width = BOLD.width(label, size) + 18
    box = f'x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="23" rx="5"'
    return width, (f'<rect {box} fill="{TILE}"/><rect class="lap" style="animation-delay:{delay:.2f}s" {box} pathLength="100" '
                   f'fill="none" stroke="#7fa8ff" stroke-width="{BORDER}" stroke-opacity=".5" stroke-linecap="round"/>')


def draw_details(rows, suffix, width, margin, column, row_height, size):
    right, small = width - margin, size - 1
    drawn, tops = [], [4]
    for i, (label, value, note) in enumerate(rows):
        top, x = tops[-1], column
        y = first = top + row_height / 2 + size * .35
        out = [text(MEDIUM, label, margin, y, size, GREY)]
        if i:
            out.append(f'<path d="M{margin} {top}.5H{right}" stroke="{LINE}"/>')
        if isinstance(value, list):
            for n, item in enumerate(value):
                if x + BOLD.width(item, small) + 18 > right:
                    x, y = column, y + 27
                box_width, box = tile(item, x, y - size * .35 - 11.5, small, 1 + i * .3 + n * .45)
                out += [box, text(BOLD, item, x + 9, y - .5, small)]
                x += box_width + 6
        else:
            lines = wrap(BOLD, value, right - column, size)
            for n, line in enumerate(lines):
                y = first + n * 18
                out.append(text(BOLD, line, column, y, size))
            x += BOLD.width(value, size) + 11
            if len(lines) == 1 and x + MEDIUM.width(note, small) <= right:
                out.append(text(MEDIUM, note, x, y, small, GREY))
            else:
                for line in wrap(MEDIUM, note, right - column, small):
                    y += 17
                    out.append(text(MEDIUM, line, column, y, small, GREY))
        drawn.append(f'<g class="row" style="animation-delay:{.3 + i * .14:.2f}s">{"".join(out)}</g>')
        tops.append(round(top + row_height + y - first))

    height = tops[-1] + 4
    tops[0], tops[-1] = 0, height
    background = backdrop(width, height, width // 47, height, 11)
    # An image can carry only one link, so the card is cut up to give the latest release its own
    for name, start, end in (("home", 0, 1), ("latest", 1, 2), ("about", 2, 5), ("open", 5, 6)):
        save(name + suffix, describe(rows[start:end]), width, tops[end] - tops[start],
             background + "".join(drawn[start:end]), DETAILS_CSS, tops[start])


def describe(rows):
    parts = []
    for label, value, note in rows:
        parts.append(f"{label}: {', '.join(value) if isinstance(value, list) else value}.")
        if note:
            parts.append(f"{note}.")
    return " ".join(parts)


def update_readme(rows, release):
    page = README.read_text("utf-8")
    for name, file in saved.items():
        page = re.sub(rf"assets/{name}\.[\w.]*svg", f"assets/{file}", page)
    alts = {"banner": TITLE, "home": describe(rows[:1]), "latest": describe(rows[1:2]),
            "about": describe(rows[2:5]), "open": describe(rows[5:])}
    for name, alt in alts.items():
        page = re.sub(rf'(src="assets/{name}\.[^>]* alt=")[^"]*', lambda m: m[1] + html.escape(alt), page)
    page = re.sub(rf'(<a href="https://github\.com/{USER}/)[^"]*', lambda m: m[1] + release, page)
    README.write_text(page, "utf-8", newline="\n")


def main():
    release, about = latest_release()
    rows = [
        ("Home", "Kael Core", "Scripts and UI/UX for FiveM"),
        ("Latest release", release, about),
        ("Frameworks", FRAMEWORKS, ""),
        ("Core Tech", CORE_TECH, ""),
        ("AI Integration", AI_TOOLS, ""),
        ("Open for", "FiveM Custom Scripts, UI/UX Designs and Discord bots", "Got an idea? Bring it to Discord"),
    ]
    draw_banner()
    draw_buttons()
    draw_details(rows, "", 846, 24, 138, 54, 13.5)
    draw_details(rows, "-small", 400, 20, 116, 37, 12.5)
    update_readme(rows, release)


if __name__ == "__main__":
    main()
