#!/usr/bin/env python3
"""Turn a UX Audit Assistant report (Markdown) into a designed PDF.

Usage:
    python make_pdf.py audit.md "UX Audit - Product.pdf" --image screen.png

Repeat --image for each reviewed screen, in order. Needs reportlab.
Prints warnings when the report breaks the audit's own rules.
"""
import argparse
import datetime
import io
import math
import os
import re
import sys
from xml.sax.saxutils import escape

try:
    from PIL import Image as PILImage
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (CondPageBreak, Flowable, KeepTogether, PageBreak,
                                    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)
except ImportError:
    sys.exit("reportlab is not installed. Run: pip install reportlab")

# ---------- Design tokens ----------
PINE, INK, MUTED, FAINT = map(HexColor, ("#0C3B37", "#16211F", "#55645F", "#A9B5B0"))
LINE, MIST, MINT, MINT_TEXT, LEAF = map(HexColor, ("#D9E0DC", "#F2F5F3", "#DDF0E6", "#BFDCD0", "#0B6B57"))
# level: (fill, text on fill, word)
SEVERITY = {4: ("#A3123A", "#FFFFFF", "Catastrophe"), 3: ("#D3451F", "#FFFFFF", "Major"),
            2: ("#F4B740", "#16211F", "Minor"), 1: ("#C5D3DD", "#16211F", "Cosmetic")}
VERDICTS = {"Not ready": 4, "Needs revision": 3, "Ready after minor fixes": 2, "Ready": 0}
READY = ("#9BE0B8", "#0C3B37")
EDGE, RAIL = 54, 104  # page margin, and the left column that holds labels

ISSUE = re.compile(r"^###\s+(U\d+)\.\s+(.*?),?\s*Severity\s+([1-4])\s*$", re.I)
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = [  # pattern, then light, regular, bold, italic
    (os.path.join(HERE, "..", "fonts", "Montserrat-%s.ttf"), "Light", "Regular", "SemiBold", "Italic"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf", "", "", "-Bold", "-Oblique"),
    ("/System/Library/Fonts/Supplemental/Arial%s.ttf", "", "", " Bold", " Italic"),
    ("C:/Windows/Fonts/arial%s.ttf", "", "", "bd", "i"),
]


def load_fonts(text):
    """Use the bundled font, or a system font if that covers more of the text."""
    best = None
    for n, (pattern, *variants) in enumerate(FONTS):
        paths = [pattern % v for v in variants]
        if not all(os.path.exists(p) for p in paths[:3]):
            continue
        if not os.path.exists(paths[3]):
            paths[3] = paths[1]
        glyphs = TTFont(f"UX{n}", paths[1]).face.charToGlyph
        missing = len(missing_characters(text, glyphs))
        if best is None or missing < best[0]:
            best = (missing, paths, glyphs)
    if best is None:
        return "Helvetica", "Helvetica", "Helvetica-Bold", None
    for name, path in zip(("UX-L", "UX", "UX-B", "UX-I"), best[1]):
        pdfmetrics.registerFont(TTFont(name, path))
    pdfmetrics.registerFontFamily("UX", normal="UX", bold="UX-B", italic="UX-I", boldItalic="UX-B")
    return "UX-L", "UX", "UX-B", best[2]


def missing_characters(text, glyphs):
    def ok(ch):
        if ch.isspace():
            return True
        if glyphs is not None:
            return ord(ch) in glyphs
        try:
            ch.encode("cp1252")
            return True
        except UnicodeEncodeError:
            return False
    return sorted({ch for ch in text if not ok(ch)})


def inline(text):
    text = escape(text.strip())
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<link href="\2" color="#0B6B57">\1</link>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])", r"<i>\1</i>", text)
    return re.sub(r"`([^`]+)`", r"\1", text)


def plain(text):
    return re.sub(r"[*`]", "", text).strip()


def cells(row):
    return [c.replace("\\|", "|").strip() for c in re.split(r"(?<!\\)\|", row.strip().strip("|"))]


def parse(md):
    """Return the title and a list of (kind, value) blocks."""
    title, blocks, lines, i = "UX Audit", [], md.splitlines(), 0
    while i < len(lines):
        line = lines[i].rstrip()
        s = line.strip()
        if not s or s.startswith("```") or re.fullmatch(r"-{3,}", s):
            i += 1
        elif s.startswith("# "):
            title = plain(s[2:])
            i += 1
        elif s.startswith("## "):
            blocks.append(("h2", plain(s[3:])))
            i += 1
        elif s.startswith("### "):
            m = ISSUE.match(s)
            blocks.append(("issue", (m[1], plain(m[2]), int(m[3]))) if m else ("h3", plain(s[4:])))
            i += 1
        elif s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                if not re.fullmatch(r"[|\s:\-]+", lines[i].strip()):
                    rows.append(cells(lines[i]))
                i += 1
            if rows:
                blocks.append(("table", rows))
        else:
            m = re.match(r"^(?:([-*])|(\d+)[.)])\s+(.*)", s)
            text = m[3] if m else s
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"^\s*(#|\||[-*]\s|\d+[.)]\s|```)", lines[i]):
                text += " " + lines[i].strip()
                i += 1
            blocks.append(("bullet", (m[2] + "." if m[2] else "•", text)) if m else ("p", text))
    return title, blocks


def find_verdict(blocks):
    inside = False
    for kind, value in blocks:
        if kind == "h2":
            inside = "verdict" in value.lower()
        elif inside and kind == "p":
            text = plain(value)
            provisional = text.lower().startswith("provisional")
            text = re.sub(r"^provisional:?\s*", "", text, flags=re.I)
            for name in VERDICTS:
                if text.lower().startswith(name.lower()):
                    # "Provisional" may come before or straight after the verdict
                    rest = text[len(name):].lstrip(" :.,(-").lower()
                    return name, provisional or rest.startswith("provisional")
    return None, False


def check(blocks, verdict):
    levels = [v[2] for k, v in blocks if k == "issue"]
    top = max(levels, default=0)
    expected = {4: "Not ready", 3: "Needs revision", 2: "Ready after minor fixes"}.get(top, "Ready")
    notes = []
    if verdict is None:
        notes.append("no recognised verdict found under 'Final verdict'")
    elif verdict != expected:
        notes.append(f"verdict is '{verdict}' but the highest severity ({top}) calls for '{expected}'")
    if levels != sorted(levels, reverse=True):
        notes.append("issues are not in order of severity")
    text = "\n".join(str(v) for _, v in blocks)
    for kind, value in blocks:
        if kind == "h3" and re.match(r"U\d+", value):
            notes.append(f"issue heading not in the expected format: {value}")
        if kind == "table" and len(value[0]) > 1 and "heuristic" in value[0][1].lower() and len(value) != 11:
            notes.append(f"heuristic table has {len(value) - 1} rows, expected 10")
    known = {v[0] for k, v in blocks if k == "issue"}
    unknown = sorted(set(re.findall(r"\bU\d+\b", text)) - known)
    if unknown:
        notes.append("refers to issues that don't exist: " + ", ".join(unknown))
    return notes


# ---------- Pictures ----------
def open_image(path):
    im = PILImage.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        flat = PILImage.new("RGB", im.size, "white")
        flat.paste(im, mask=im.split()[3])
        im = flat
    im = im.convert("RGB")
    if im.width > 2000:
        im = im.resize((2000, max(1, round(im.height * 2000 / im.width))))
    return im


def reader(im):
    buf = io.BytesIO()
    im.save(buf, "PNG")
    buf.seek(0)
    return ImageReader(buf)


class Screens(Flowable):
    """One or more pictures side by side at the same height."""

    def __init__(self, pics, max_w, max_h, gap=12):
        super().__init__()
        self.pics, self.gap = pics, gap
        ratios = sum(p.width / p.height for p in pics)
        self.height = min(max_h, (max_w - gap * (len(pics) - 1)) / ratios)
        self.width = self.height * ratios + gap * (len(pics) - 1)

    def wrap(self, *_):
        return self.width, self.height

    def draw(self):
        x, c = 0, self.canv
        for p in self.pics:
            w = self.height * p.width / p.height
            c.drawImage(reader(p), x, 0, w, self.height)
            c.setStrokeColor(LINE)
            c.setLineWidth(.75)
            c.rect(x, 0, w, self.height)
            x += w + self.gap


# ---------- Small drawn parts ----------
class Status(Flowable):
    """Result marker: shape and colour both carry the meaning."""

    def __init__(self, text):
        super().__init__()
        t = text.lower()
        self.kind = "issue" if t.startswith("issue") else "ok" if t.startswith("no issue") else "na" if t.startswith("not") else ""
        self.width, self.height = 11, 11

    def wrap(self, *_):
        return 11, 12

    def draw(self):
        c = self.canv
        c.setLineWidth(1.5)
        c.setLineCap(1)
        if self.kind == "issue":
            c.setFillColor(HexColor(SEVERITY[3][0]))
            c.circle(5.5, 5, 5.5, stroke=0, fill=1)
            c.setStrokeColor(white)
            c.line(5.5, 4.8, 5.5, 7.6)
            c.line(5.5, 2.4, 5.5, 2.4)
        elif self.kind == "ok":
            c.setStrokeColor(LEAF)
            c.lines([(1, 5, 4, 2), (4, 2, 10, 8.5)])
        elif self.kind == "na":
            c.setStrokeColor(FAINT)
            c.line(2, 5, 9, 5)


class Chips(Flowable):
    """Issue IDs, coloured by severity."""

    def __init__(self, ids, levels, font):
        super().__init__()
        self.ids, self.levels, self.font = ids, levels, font

    def wrap(self, w, h):
        self.per = max(1, int((w + 4) // 32))
        self.height = 19 * math.ceil(len(self.ids) / self.per) - 3
        return w, self.height

    def draw(self):
        c = self.canv
        for n, uid in enumerate(self.ids):
            x, y = 32 * (n % self.per), self.height - 16 - 19 * (n // self.per)
            fill, text, _ = SEVERITY.get(self.levels.get(uid), ("#D9E0DC", "#16211F", ""))
            c.setFillColor(HexColor(fill))
            c.roundRect(x, y, 28, 16, 3, stroke=0, fill=1)
            c.setFillColor(HexColor(text))
            c.setFont(self.font, 7.8)
            c.drawCentredString(x + 14, y + 5, uid)


class Effort(Flowable):
    """Low, Medium or High as one, two or three filled bars."""

    def __init__(self, text, font):
        super().__init__()
        self.text, self.font = text, font
        self.n = {"low": 1, "medium": 2, "high": 3}.get(text.lower(), 0)

    def wrap(self, w, h):
        return w, 14

    def draw(self):
        c, x = self.canv, 0
        if self.n:
            for n in range(3):
                c.setFillColor(PINE if n < self.n else LINE)
                c.rect(n * 7, 3, 5, 4 + 3 * n, stroke=0, fill=1)
            x = 28
        c.setFillColor(INK)
        c.setFont(self.font, 8.6)
        c.drawString(x, 3.5, self.text)


class Rail(Flowable):
    """Takes no space; draws the severity tile in the left column."""

    def __init__(self, level, font):
        super().__init__()
        self.level, self.font = level, font

    def wrap(self, *_):
        return 0, 0

    def draw(self):
        c = self.canv
        fill, text, word = SEVERITY[self.level]
        c.setFillColor(HexColor(fill))
        c.roundRect(-RAIL, -64, 78, 62, 5, stroke=0, fill=1)
        c.setFillColor(HexColor(text))
        c.setFont(self.font, 27)
        c.drawString(-RAIL + 10, -34, str(self.level))
        c.setFont(self.font, 8.4)
        c.drawString(-RAIL + 10, -53, word)


class Heading(Flowable):
    """Section heading: rule, number in the left column, title, PDF bookmark."""

    def __init__(self, number, para, title, light):
        super().__init__()
        self.number, self.para, self.title, self.light = number, para, title, light

    def wrap(self, w, h):
        self.w = w
        self.ph = self.para.wrap(w - RAIL, h)[1]
        self.height = self.ph + 26
        return w, self.height

    def draw(self):
        c = self.canv
        c.setStrokeColor(PINE)
        c.setLineWidth(1.25)
        c.line(0, self.height, self.w, self.height)
        c.setFillColor(LEAF)
        c.setFont(self.light, 20)
        c.drawString(0, self.height - 32, self.number)
        self.para.drawOn(c, RAIL, 12)
        key = f"s{id(self)}"
        c.bookmarkPage(key)
        c.addOutlineEntry(self.title, key, 0)


# ---------- Report ----------
def cap(text):
    """Capital first letter, for text that now stands apart from its label."""
    return text[:1].upper() + text[1:]


def split_label(text):
    m = re.match(r"^\*\*(.+?):?\*\*:?\s*(.*)$", text.strip(), re.S)
    return (m[1].strip().rstrip(":"), m[2].strip()) if m else ("", text)


def build(md, out, images, size, date):
    light, font, bold, glyphs = load_fonts(md)
    title, blocks = parse(md)
    verdict, provisional = find_verdict(blocks)
    for note in check(blocks, verdict):
        print("WARNING:", note)
    missing = missing_characters(md, glyphs)
    if missing:
        print("WARNING: the font can't show these characters:", " ".join(missing))

    W, H = size
    width = W - 2 * EDGE
    main = width - RAIL
    name = re.sub(r"^UX Audit:\s*", "", title, flags=re.I)
    levels = {v[0]: v[2] for k, v in blocks if k == "issue"}
    pics = [open_image(p) for p in images]
    verdict_text = (("Provisional: " if provisional else "") + verdict) if verdict else ""
    level = VERDICTS.get(verdict, 0)
    v_fill, v_text = SEVERITY[level][:2] if level else READY

    def style(**kw):
        base = dict(fontName=font, fontSize=9.2, leading=14.7, textColor=INK, splitLongWords=1)
        base.update(kw)
        return ParagraphStyle("s", **base)
    body = style(spaceAfter=7)
    lead = style(fontName=light, fontSize=12.6, leading=19.9, textColor=PINE, spaceAfter=8)
    label = style(fontName=bold, fontSize=8.4, leading=14.7, textColor=MUTED)
    h2 = style(fontName=bold, fontSize=18.9, leading=24.2, textColor=PINE)
    h3 = style(fontName=bold, fontSize=10.8, leading=15.5, spaceBefore=6, spaceAfter=4)
    meta = style(fontSize=8.4, leading=12.6, textColor=MUTED, spaceAfter=2)
    issue_title = style(fontName=bold, fontSize=13.5, leading=18.4, spaceAfter=7)
    note = style(fontSize=8.4, leading=13.2, textColor=MUTED, spaceAfter=2)
    cell = style(fontSize=8.4, leading=12.2)
    cell_b = style(fontName=bold, fontSize=8.4, leading=12.2)
    head = style(fontSize=7.9, leading=11.6, textColor=MUTED)
    fix_title = style(fontName=bold, fontSize=9.7, leading=14.1)

    def grid(rows, widths, pad=6, rule=LINE, header=False, extra=()):
        t = Table(rows, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), pad),
            ("BOTTOMPADDING", (0, 0), (-1, -1), pad)]
            + ([("LINEBELOW", (0, 0), (-1, -1), .6, rule)] if rule else []) + list(extra)))
        return t

    def beside(left, right, style_right=body):
        """A label in the left column with its text beside it."""
        if len(right) > 2200:  # too long for one table row, so let it flow
            return [grid([["", Paragraph(inline(left), label)]], [RAIL, main], 0, None),
                    *indent(Paragraph(inline(right), style_right))]
        return [grid([[Paragraph(inline(left), label), Paragraph(inline(cap(right)), style_right)]], [RAIL, main], 2.5, None)]

    def indent(para):
        s = para.style.clone("i")
        s.leftIndent += RAIL
        return [Paragraph(para.text, s)]

    def panel(heading, text, fill, color):
        heads = style(fontName=bold, fontSize=8.4, leading=12.6, textColor=color)
        inner = [Paragraph(inline(heading), heads), Spacer(1, 1.5), Paragraph(inline(cap(text)), style(fontSize=9.2, leading=14.4))]
        if len(text) > 2000:
            return inner
        t = Table([[inner]], colWidths=[main])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), fill), ("ROUNDEDCORNERS", [5] * 4),
                               ("LEFTPADDING", (0, 0), (-1, -1), 12), ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                               ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 9)]))
        return [t]

    def issue_card(uid, text, lvl, parts):
        fields = [split_label(p) for p in parts]
        find = lambda *keys: next((f for f in fields if f[0].lower().startswith(keys)), None)
        evidence, heuristic = find("evidence"), find("heuristic")
        why, reason, fix = find("why"), find("severity"), find("fix", "recommend")
        used = [f for f in (evidence, heuristic, why, reason, fix) if f]
        flow = [Rail(lvl, bold), Paragraph(f"<b>{uid}</b>" + (f"&nbsp;&nbsp;&nbsp;{inline('Heuristic ' + heuristic[1])}" if heuristic else ""), meta),
                Paragraph(inline(text), issue_title)]
        if evidence:
            kind = re.search(r"\((.+?)\)", evidence[0])
            flow += panel("Evidence" + (f": {kind[1].lower()}" if kind else ""), evidence[1], MIST, MUTED) + [Spacer(1, 8)]
        if why:
            flow.append(Paragraph(f"<b>Why it matters:</b> {inline(why[1])}", body))
        for f in fields:
            if f not in used:
                flow.append(Paragraph((f"<b>{inline(f[0])}:</b> " if f[0] else "") + inline(f[1]), body))
        if reason:
            flow.append(Paragraph(f"<b>Why severity {lvl}:</b> {inline(reason[1])}", note))
        if fix:
            flow += [Spacer(1, 7)] + panel("Fix", fix[1], MINT, LEAF)
        # The column shift is a table-free indent, so long cards can still break across pages.
        return KeepTogether([Shift(f) for f in flow] + [Spacer(1, 20)])

    class Shift(Flowable):
        """Draws any flowable in the main column."""

        def __init__(self, f):
            super().__init__()
            self.f = f

        def getSpaceBefore(self):
            return self.f.getSpaceBefore()

        def getSpaceAfter(self):
            return self.f.getSpaceAfter()

        def wrap(self, w, h):
            self.fh = self.f.wrapOn(self.canv, main, h)[1] if getattr(self, "canv", None) else self.f.wrap(main, h)[1]
            return w, self.fh

        def split(self, w, h):
            self.f.canv = getattr(self, "canv", None)
            return [Shift(p) for p in self.f.splitOn(self.canv, main, h)]

        def draw(self):
            self.f.drawOn(self.canv, RAIL, 0)

    def generic_table(rows):
        """Each column fits its longest word; spare width goes to the longest text."""
        cols = len(rows[0])
        measure = lambda t: pdfmetrics.stringWidth(t, bold, 8.4)
        least, extra = [], []
        for c in range(cols):
            texts = [plain(r[c]) for r in rows]
            low = min(max(measure(w) for t in texts for w in (t.split() or [""])) + 12, width * .4)
            least.append(low)
            extra.append(max(min(max(map(measure, texts)) + 12, width * .7) - low, .1))
        spare = width - sum(least)
        widths = ([w * width / sum(least) for w in least] if spare < 0
                  else [w + e * spare / sum(extra) for w, e in zip(least, extra)])
        return grid([[Paragraph(inline(c), cell if n else head) for c in r] for n, r in enumerate(rows)], widths, header=True)

    def heuristics_table(rows):
        out_rows = [[Paragraph(inline(rows[0][0]), head), Paragraph(inline(rows[0][1]), head), "",
                     Paragraph(inline(rows[0][2]), head), Paragraph(inline(rows[0][3]), head)]]
        for r in rows[1:]:
            quiet = r[2].lower().startswith("not")
            out_rows.append([Paragraph(inline(r[0]), head), Paragraph(inline(r[1]), cell_b), Status(r[2]),
                             Paragraph(inline(r[2]), head if quiet else cell), Paragraph(inline(r[3]), cell)])
        return grid(out_rows, [22, 152, 17, 78, width - 269], 5.2, header=True, extra=[("RIGHTPADDING", (2, 0), (2, -1), 0)])

    def fixes_table(rows):
        number = style(fontName=light, fontSize=16.2, leading=14.5, textColor=LEAF)
        out_rows = [[Paragraph(inline(c), head) for c in rows[0]]]
        for r in rows[1:]:
            ids = re.findall(r"U\d+", r[2])
            out_rows.append([Paragraph(inline(r[0]), number), Paragraph(inline(r[1]), fix_title),
                             Chips(ids, levels, bold) if ids else Paragraph(inline(r[2]), cell), Effort(plain(r[3]), font)])
        return grid(out_rows, [RAIL / 2, width - RAIL / 2 - 190, 100, 90], 8.5, header=True, extra=[("TOPPADDING", (0, 1), (0, -1), 4.5)])

    # ----- Cover -----
    reason = ""
    inside = False
    for kind, value in blocks:
        if kind == "h2":
            inside = "verdict" in value.lower()
        elif inside and kind == "p" and not reason and verdict:
            reason = re.sub(r"^\(?provisional\)?[:.,]?\s*", "", split_label(value)[1], flags=re.I)

    def cover(c, doc):
        c.saveState()
        fs = 42
        while True:
            t = Paragraph(escape(name), style(fontName=bold, fontSize=fs, leading=fs * 1.06, textColor=white))
            th = t.wrap(width * .94, H)[1]
            if th <= fs * 1.06 * (2 if fs > 34 else 3) + 1 or fs <= 22:
                break
            fs -= 2
        why = Paragraph(inline(cap(reason)), style(fontName=light, fontSize=12.2, leading=18.9, textColor=MINT_TEXT)) if reason and len(reason) < 420 else None
        wh = why.wrap(width * .82, H)[1] if why else 0
        y_title = H - EDGE - 52
        y_tag = y_title - th - 52
        y_why = y_tag - 16 - wh
        y_pic = y_why - 30
        floor = EDGE + 104  # severity counts live below this line
        shown = []
        for p in pics[:3]:
            tall = p.height / p.width > 2.2
            p = p.crop((0, 0, p.width, int(p.width * 2.1))) if tall else p
            if shown and sum(q.width / q.height for q in shown + [p]) > 2.6:
                break  # another screen would make them all too small to read
            shown.append(p)
        row = Screens(shown, width, max(y_pic - floor, 60)) if shown else None
        edge = y_pic - row.height * .55 if row else floor + 6
        c.setFillColor(PINE)
        c.rect(-2, edge, W + 4, H - edge + 2, stroke=0, fill=1)
        c.setFillColor(MINT_TEXT)
        c.setFont(bold, 9.5)
        c.drawString(EDGE, H - EDGE - 6, "UX audit")
        c.setFont(font, 9.5)
        c.drawRightString(W - EDGE, H - EDGE - 6, date)
        t.drawOn(c, EDGE, y_title - th)
        if verdict_text:
            tw = pdfmetrics.stringWidth(verdict_text, bold, 11.7) + 24
            c.setFillColor(HexColor(v_fill))
            c.roundRect(EDGE, y_tag, tw, 27, 4, stroke=0, fill=1)
            c.setFillColor(HexColor(v_text))
            c.setFont(bold, 11.7)
            c.drawString(EDGE + 12, y_tag + 9, verdict_text)
        if why:
            why.drawOn(c, EDGE, y_why)
        if row:
            row.canv = c
            row.drawOn(c, EDGE, y_pic - row.height)
        gap = 14
        col = (width - 3 * gap) / 4
        for n, lvl in enumerate((4, 3, 2, 1)):
            x, count = EDGE + n * (col + gap), sum(1 for v in levels.values() if v == lvl)
            c.setFillColor(HexColor(SEVERITY[lvl][0]) if count else LINE)
            c.rect(x, EDGE + 62, col, 5, stroke=0, fill=1)
            c.setFillColor(INK if count else FAINT)
            c.setFont(light, 32.4)
            c.drawString(x - 1, EDGE + 22, str(count))
            c.setFillColor(INK if count else MUTED)
            c.setFont(font, 8.8)
            c.drawString(x, EDGE + 2, f"{SEVERITY[lvl][2]}, severity {lvl}")
        c.restoreState()

    def later(c, doc):
        c.saveState()
        c.setFont(font, 7.9)
        c.setFillColor(MUTED)
        short = name if len(name) < 80 else name[:77] + "..."
        c.drawString(EDGE, 30, f"UX audit: {short}")
        c.drawRightString(W - EDGE, 30, str(doc.page))
        c.restoreState()

    def make_table(rows, section):
        cols = len(rows[0])
        rows = [(r + [""] * cols)[:cols] for r in rows]
        special = {"3": heuristics_table, "6": fixes_table}.get(section) if cols == 4 else None
        return (special or generic_table)(rows)

    def room(i, section):
        """Space a section needs to start here instead of on a new page."""
        kind, value = blocks[i] if i < len(blocks) else ("", "")
        if kind == "table":
            return min(make_table(value, section).wrap(width, H)[1] + 58, H - 200)
        return 260 if kind == "issue" or "verdict" in blocks[i - 1][1].lower() else 130

    # ----- Pages -----
    story, section, i = [Spacer(1, 1), PageBreak()], "", 0
    while i < len(blocks):
        kind, value = blocks[i]
        i += 1
        if kind == "h2":
            m = re.match(r"^(\d+)[.)]\s*(.*)$", value)
            number, text = (m[1], m[2]) if m else ("", value)
            section = number
            if len(story) > 2:
                story.append(Spacer(1, 18))
            story += [CondPageBreak(room(i, section)), Heading(number, Paragraph(inline(text), h2), text, light), Spacer(1, 6)]
        elif kind == "h3":
            story += [CondPageBreak(60), *indent(Paragraph(inline(value), h3))]
        elif kind == "issue":
            parts = []
            while i < len(blocks) and blocks[i][0] in ("bullet", "p"):
                parts.append(blocks[i][1][1] if blocks[i][0] == "bullet" else blocks[i][1])
                i += 1
            story.append(issue_card(*value, parts))
        elif kind == "table":
            story.append(make_table(value, section))
        elif kind == "bullet":
            left, text = split_label(value[1])
            if left and value[0] == "•":
                story += beside(left, text)
            elif value[0] == "•":
                story += indent(Paragraph("•&nbsp;&nbsp;" + inline(value[1]), body))
            else:
                story.append(grid([["", Paragraph(value[0].rstrip("."), style(fontName=bold, textColor=LEAF)), Paragraph(inline(value[1]), body)]], [RAIL, 20, main - 20], 1.5, None))
        elif section == "7" and verdict and plain(value).startswith((verdict, "Provisional")):
            inner = [Paragraph(escape(verdict_text), style(fontName=bold, fontSize=21.6, leading=28.1, textColor=white, spaceAfter=5)),
                     Paragraph(inline(cap(reason)), style(fontName=light, fontSize=11.2, leading=17.9, textColor=MINT_TEXT))]
            if len(reason) < 2000:
                t = Table([[inner]], colWidths=[width])
                t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PINE), ("ROUNDEDCORNERS", [6] * 4),
                                       ("LEFTPADDING", (0, 0), (-1, -1), 20), ("RIGHTPADDING", (0, 0), (-1, -1), 40),
                                       ("TOPPADDING", (0, 0), (-1, -1), 14), ("BOTTOMPADDING", (0, 0), (-1, -1), 20)]))
                story += [t, Spacer(1, 18)]
            else:
                story += indent(Paragraph(inline(value), body))
        elif kind == "p":
            left, text = split_label(value)
            if left and not text:
                story += indent(Paragraph(inline(left), h3))
            elif left:
                story += beside(left, text)
            else:
                story += indent(Paragraph(inline(value), lead if section == "2" else body))

    # Keep the verdict and next tests on one page, so no stray line ends the report
    last = max((n for n, f in enumerate(story) if isinstance(f, Heading)), default=None)
    if last is not None and section == "7":
        story[last:] = [KeepTogether(story[last:])]

    # Full screens, when the cover can't show them properly
    if len(pics) > 1 or any(p.height / p.width > 2.2 for p in pics):
        story += [PageBreak(), Heading("", Paragraph("Reviewed screens", h2), "Reviewed screens", light), Spacer(1, 6)]
        caption = style(fontName=bold, fontSize=9.5, leading=14.5, spaceAfter=6)
        n = 0
        while n < len(pics):
            p, ratio = pics[n], pics[n].height / pics[n].width
            if ratio > 2.6:  # one very long screen: show it in slices
                slices = math.ceil(ratio / 2.6)
                step = math.ceil(p.height / slices)
                group = [p.crop((0, k * step, p.width, (k + 1) * step)) for k in range(slices)]
                if p.height < step * slices:  # keep the padding under the last slice white
                    pad = PILImage.new("RGB", (p.width, step), "white")
                    pad.paste(p.crop((0, (slices - 1) * step, p.width, p.height)), (0, 0))
                    group[-1] = pad
                text, tallest, n = f"Screen {n + 1}, continued from left to right", 560, n + 1
            elif 1.2 < ratio and n + 1 < len(pics) and 1.2 < pics[n + 1].height / pics[n + 1].width <= 2.6:
                group, text, tallest, n = pics[n:n + 2], f"Screens {n + 1} and {n + 2}", 560, n + 2
            else:
                group, text, tallest, n = [p], f"Screen {n + 1}", 395 if ratio > 1.2 else 330, n + 1
            story.append(KeepTogether([Paragraph(text, caption), Screens(group, width, tallest), Spacer(1, 22)]))

    SimpleDocTemplate(out, pagesize=size, leftMargin=EDGE - 6, rightMargin=EDGE - 6, topMargin=50, bottomMargin=46,
                      title=title, author="UX Audit Assistant").build(story, onFirstPage=cover, onLaterPages=later)
    print("Created", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report")
    ap.add_argument("output")
    ap.add_argument("--image", action="append", default=[], help="a reviewed screen; repeat for more")
    ap.add_argument("--date", help="report date, default today")
    ap.add_argument("--letter", action="store_true", help="US Letter instead of A4")
    a = ap.parse_args()
    today = datetime.date.today()
    with open(a.report, encoding="utf-8-sig") as f:
        source = f.read()
    build(source, a.output, a.image, letter if a.letter else A4, a.date or f"{today.day} {today:%B %Y}")
