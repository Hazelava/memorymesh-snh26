"""Build the MemoryMesh SNH'26 submission slide deck: submission/MemoryMesh_SNH26.pptx."""
from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
SUBMISSION_DIR = Path(__file__).resolve().parent
OUT_PPTX = SUBMISSION_DIR / "MemoryMesh_SNH26.pptx"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

BG_DARK = RGBColor(0x0B, 0x0B, 0x38)       # #0B0B38
PANEL_BG = RGBColor(0x1E, 0x16, 0x50)      # #1E1650
PANEL_BORDER = RGBColor(0x3B, 0x2F, 0x7A)
ACCENT = RGBColor(0xA7, 0x8B, 0xFA)        # #A78BFA
TEXT_LIGHT = RGBColor(0xED, 0xE9, 0xFE)    # #EDE9FE
TEXT_MUTED = RGBColor(0xC4, 0xB5, 0xFD)    # #C4B5FD
GREEN = RGBColor(0x34, 0xD3, 0x99)
AMBER = RGBColor(0xFB, 0xBF, 0x24)
RED = RGBColor(0xF8, 0x71, 0x71)
FONT = "Segoe UI"


def find_screenshot(prefix: str) -> Path | None:
    """Match screenshots directly in submission/ by number prefix (01..08)."""
    for ext in (".jpeg", ".jpg", ".png"):
        matches = sorted(SUBMISSION_DIR.glob(f"{prefix}*{ext}"))
        if matches:
            return matches[0]
    return None


def set_bg(slide) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG_DARK


def add_header(slide, title: str, subtitle: str = "", slide_num: int | None = None) -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(0.42), Inches(0.08), Inches(0.46))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.8), Inches(0.32), Inches(11.4), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = FONT
    r.font.size = Pt(28)
    r.font.bold = True
    r.font.color.rgb = TEXT_LIGHT

    if subtitle:
        sb = slide.shapes.add_textbox(Inches(0.8), Inches(0.9), Inches(11.8), Inches(0.42))
        stf = sb.text_frame
        stf.word_wrap = True
        stf.margin_left = stf.margin_top = stf.margin_right = stf.margin_bottom = 0
        sp = stf.paragraphs[0]
        sr = sp.add_run()
        sr.text = subtitle
        sr.font.name = FONT
        sr.font.size = Pt(14)
        sr.font.color.rgb = TEXT_MUTED

    if slide_num is not None:
        nb = slide.shapes.add_textbox(Inches(12.2), Inches(7.05), Inches(0.7), Inches(0.3))
        ntf = nb.text_frame
        ntf.margin_left = ntf.margin_top = ntf.margin_right = ntf.margin_bottom = 0
        np = ntf.paragraphs[0]
        np.alignment = PP_ALIGN.RIGHT
        nr = np.add_run()
        nr.text = f"{slide_num}/12"
        nr.font.name = FONT
        nr.font.size = Pt(11)
        nr.font.color.rgb = TEXT_MUTED


def add_panel(slide, left, top, width, height, border_color=PANEL_BORDER, border_pt=1.0,
              fill_color=PANEL_BG):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shp.adjustments[0] = 0.04
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    shp.line.color.rgb = border_color
    shp.line.width = Pt(border_pt)
    return shp


def add_card_text(slide, left, top, width, height, heading: str, body: str,
                  head_size: int = 16, body_size: int = 13.5, head_color=ACCENT,
                  border_color=PANEL_BORDER) -> None:
    add_panel(slide, left, top, width, height, border_color=border_color)
    tb = slide.shapes.add_textbox(left + Inches(0.18), top + Inches(0.14),
                                  width - Inches(0.36), height - Inches(0.28))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p0 = tf.paragraphs[0]
    p0.space_after = Pt(5)
    r0 = p0.add_run()
    r0.text = heading
    r0.font.name = FONT
    r0.font.size = Pt(head_size)
    r0.font.bold = True
    r0.font.color.rgb = head_color

    p1 = tf.add_paragraph()
    r1 = p1.add_run()
    r1.text = body
    r1.font.name = FONT
    r1.font.size = Pt(body_size)
    r1.font.color.rgb = TEXT_LIGHT


def add_bullets(slide, left, top, width, height, items: list[tuple[str, str]],
                font_size: int = 14, gap_pt: int = 10) -> None:
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    for idx, (lead, rest) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(gap_pt)
        r_dot = p.add_run()
        r_dot.text = "•  "
        r_dot.font.name = FONT
        r_dot.font.size = Pt(font_size)
        r_dot.font.bold = True
        r_dot.font.color.rgb = ACCENT
        if lead:
            r_lead = p.add_run()
            r_lead.text = lead + " "
            r_lead.font.name = FONT
            r_lead.font.size = Pt(font_size)
            r_lead.font.bold = True
            r_lead.font.color.rgb = TEXT_LIGHT
        r_body = p.add_run()
        r_body.text = rest
        r_body.font.name = FONT
        r_body.font.size = Pt(font_size)
        r_body.font.color.rgb = TEXT_LIGHT


def add_screenshot_slot(slide, prefix: str, left, top, max_w, max_h, caption: str,
                        missing_log: list[str], cap_size: int = 11.5) -> None:
    cap_h = Inches(0.85)
    img_area_h = max_h - cap_h - Inches(0.08)
    path = find_screenshot(prefix)
    if path is None:
        missing_log.append(prefix)
        box = add_panel(slide, left, top, max_w, img_area_h, border_color=ACCENT, border_pt=1.5)
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = f"Missing screenshot: {prefix}_*"
        r.font.name = FONT
        r.font.size = Pt(14)
        r.font.color.rgb = AMBER
    else:
        with Image.open(path) as im:
            iw, ih = im.size
        scale = min(max_w / iw, img_area_h / ih)
        pw = int(iw * scale)
        ph = int(ih * scale)
        px = int(left + (max_w - pw) / 2)
        py = int(top + (img_area_h - ph) / 2)
        pic = slide.shapes.add_picture(str(path), px, py, width=pw, height=ph)
        pic.line.color.rgb = ACCENT
        pic.line.width = Pt(1.25)

    cb = slide.shapes.add_textbox(left, top + img_area_h + Inches(0.06), max_w, cap_h)
    ctf = cb.text_frame
    ctf.word_wrap = True
    ctf.margin_left = ctf.margin_top = ctf.margin_right = ctf.margin_bottom = 0
    cp = ctf.paragraphs[0]
    cr = cp.add_run()
    cr.text = caption
    cr.font.name = FONT
    cr.font.size = Pt(cap_size)
    cr.font.color.rgb = TEXT_LIGHT


def set_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def build() -> tuple[Path, list[str]]:
    bench = json.loads((ROOT / "benchmark_results.json").read_text(encoding="utf-8"))
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]
    missing: list[str] = []

    # ------------------------------------------------------------------ Slide 1: Title
    s1 = prs.slides.add_slide(blank)
    set_bg(s1)
    hero = add_panel(s1, Inches(0.8), Inches(1.0), Inches(11.73), Inches(4.5),
                     border_color=ACCENT, border_pt=1.5)
    tb = s1.shapes.add_textbox(Inches(1.25), Inches(1.4), Inches(10.8), Inches(3.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.space_after = Pt(14)
    r = p.add_run()
    r.text = "MemoryMesh"
    r.font.name = FONT
    r.font.size = Pt(52)
    r.font.bold = True
    r.font.color.rgb = TEXT_LIGHT

    p2 = tf.add_paragraph()
    p2.space_after = Pt(22)
    r2 = p2.add_run()
    r2.text = "AI memory that knows what is true now, what used to be true, and who said so."
    r2.font.name = FONT
    r2.font.size = Pt(22)
    r2.font.color.rgb = TEXT_MUTED

    p3 = tf.add_paragraph()
    p3.space_after = Pt(14)
    r3 = p3.add_run()
    r3.text = "SNH'26 | AI track | SNH-AI-03 | Solo project"
    r3.font.name = FONT
    r3.font.size = Pt(16)
    r3.font.bold = True
    r3.font.color.rgb = ACCENT

    p4 = tf.add_paragraph()
    r4 = p4.add_run()
    r4.text = "GitHub: https://github.com/Hazelava/memorymesh-snh26"
    r4.font.name = FONT
    r4.font.size = Pt(15)
    r4.font.color.rgb = TEXT_LIGHT

    badges = [
        ("8 conflict actions", "add, confirm, replace, modify, coexist, reject, dispute, backfill"),
        ("Bitemporal SQLite", "Valid time + transaction time; zero deletes"),
        ("58 pytest tests", "Engine, extractor, FastAPI, Streamlit UI, benchmark"),
    ]
    for idx, (bh, bb) in enumerate(badges):
        add_card_text(s1, Inches(0.8 + idx * 4.01), Inches(5.8), Inches(3.71), Inches(1.15),
                      bh, bb, head_size=15, body_size=12.5)
    set_notes(s1, "Hi, I built MemoryMesh for challenge SNH-AI-03 as a solo entry. Most agent memory stores text and retrieves it later, even when facts conflict or go stale. MemoryMesh decides what to keep, replace, refine, or reject, and logs every reason.")

    # ------------------------------------------------------------------ Slide 2: The problem
    s2 = prs.slides.add_slide(blank)
    set_bg(s2)
    add_header(s2, "The problem: naive memory fails on real facts",
               "Example: Server A's Python version changes across configs, tickets, rumors, and environments.", 2)

    probs = [
        ("1. Outdated facts linger",
         "config.yaml records Server A on Python 3.10 in Jan 2025. Ticket INFRA-482 upgrades it to 3.12 in Mar 2026. Append-only memory returns both.",
         PANEL_BORDER),
        ("2. Weak sources overwrite truth",
         "A #random chat rumor (trust 0.25) claims Server A runs Python 3.9. Last-write-wins overwrites the trusted 3.12 record.",
         RED),
        ("3. Duplicates & aliases distort trust",
         "\"srv-a\" and \"the A server\" look like separate systems without entity resolution, while repeating one claim from the same source shouldn't inflate confidence.",
         AMBER),
        ("4. Contexts collide",
         "Staging runs Python 3.11 while global production runs 3.12.4. Flat key-value memory overwrites one environment with the other.",
         PANEL_BORDER),
    ]
    for i, (h, b, bc) in enumerate(probs):
        col = i % 2
        row = i // 2
        add_card_text(s2, Inches(0.8 + col * 6.0), Inches(1.5 + row * 2.08),
                      Inches(5.73), Inches(1.88), h, b, head_size=17, body_size=13.5, border_color=bc)

    add_card_text(s2, Inches(0.8), Inches(5.75), Inches(11.73), Inches(1.15),
                  "Measured impact on 85 generated conflict questions (benchmark_results.json)",
                  "Append-all scores 11.8% accuracy and Last-write-wins scores 41.2% — even with entity resolution and known-on filtering given for free.",
                  head_size=14, body_size=13, border_color=ACCENT)
    set_notes(s2, "When facts arrive over time, naive memory breaks in four ways shown with Server A. Old versions linger, rumors overwrite configs, aliases split history, and staging overwrites production. That is why the baselines fail on most conflict questions.")

    # ------------------------------------------------------------------ Slide 3: Who it is for
    s3 = prs.slides.add_slide(blank)
    set_bg(s3)
    add_header(s3, "Who it is for",
               "Built for two realistic groups dealing with changing facts from mixed sources.", 3)

    add_card_text(
        s3, Inches(0.8), Inches(1.65), Inches(5.7), Inches(3.2),
        "AI agent developers",
        "• Need agents to read what is true now without acting on stale config or chat rumors.\n\n"
        "• Fetch environment-specific state via GET /context_pack or MemoryStore.context_pack().\n\n"
        "• Surface disputed or needs_review warnings directly before an agent executes a tool.",
        head_size=19, body_size=14, border_color=ACCENT)

    add_card_text(
        s3, Inches(6.83), Inches(1.65), Inches(5.7), Inches(3.2),
        "Teams keeping operational knowledge",
        "• Track infrastructure versions, regions, owners, and build targets across configs, tickets, wikis, and chat.\n\n"
        "• Preserve full history so incident reviews can ask what was believed on a past date.\n\n"
        "• Settle ties and broken dependencies in a human review queue.",
        head_size=19, body_size=14, border_color=ACCENT)

    add_card_text(
        s3, Inches(0.8), Inches(5.15), Inches(11.73), Inches(1.45),
        "How teams integrate it today",
        "Python library (MemoryStore)  ·  FastAPI REST service (10 endpoints in api.py)  ·  Streamlit workspace (8 interactive views)",
        head_size=15, body_size=14)
    set_notes(s3, "I built MemoryMesh for AI agent developers who need clean context packs with warnings, and for teams tracking operational facts across configs, tickets, and chat where history and accountability matter.")

    # ------------------------------------------------------------------ Slide 4: The solution in one picture
    s4 = prs.slides.add_slide(blank)
    set_bg(s4)
    add_header(s4, "The solution in one picture",
               "What happens inside MemoryMesh when a new claim arrives.", 4)

    flow = [
        ("1 · Extract",
         "Gemini REST API turns free text into JSON:\nentity, attribute, value, context, confidence, valid_from.\n\nOffline fallback handles Python sentences.",
         "memorymesh/extractor.py"),
        ("2 · Resolve",
         "normalize_entity() maps \"Server A\", \"srv-a\", and \"the A server\" to one canonical key.\n\nnormalize_attribute() aligns property names.",
         "memorymesh/entity.py"),
        ("3 · Decide",
         "Pure rule engine weighs source trust (0.25-0.95), 180-day age decay, context, and refinement.\n\nPicks 1 of 8 actions with scores and reason.",
         "memorymesh/engine.py"),
        ("4 · Remember & explain",
         "SQLite stores bitemporal facts (valid time + recorded time) and appends an audit row to events.\n\nNothing is ever deleted.",
         "memorymesh/store.py"),
    ]
    box_w = Inches(2.62)
    box_h = Inches(3.68)
    gap_w = Inches(0.42)
    start_x = Inches(0.8)
    top_y = Inches(1.55)
    for i, (fh, fb, ffile) in enumerate(flow):
        x = start_x + i * (box_w + gap_w)
        add_card_text(s4, x, top_y, box_w, box_h, fh, f"{fb}\n\n[{ffile}]",
                      head_size=17, body_size=12.5, border_color=ACCENT)
        if i < 3:
            arr = s4.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,
                                      x + box_w + Inches(0.06), top_y + Inches(1.62),
                                      Inches(0.30), Inches(0.36))
            arr.fill.solid()
            arr.fill.fore_color.rgb = ACCENT
            arr.line.fill.background()

    add_card_text(s4, Inches(0.8), Inches(5.55), Inches(11.73), Inches(1.22),
                  "Design choice: separate extraction from judgment",
                  "I chose to let Gemini only extract structured claims at temperature 0. Deterministic Python rules make every keep, replace, reject, and dispute decision so outcomes stay repeatable and explainable.",
                  head_size=15, body_size=13.5, border_color=PANEL_BORDER)
    set_notes(s4, "Here is the pipeline end to end. First Gemini extracts a claim. Second, entity resolution merges aliases like srv-a. Third, the rule engine weighs trust and age to choose one of eight actions. Fourth, SQLite saves both the fact and the audit event.")

    # ------------------------------------------------------------------ Slide 5: The decisions
    s5 = prs.slides.add_slide(blank)
    set_bg(s5)
    add_header(s5, "Eight deterministic memory decisions",
               "Every incoming claim resolves to one action in memorymesh/engine.py with a stored reason.", 5)

    decisions = [
        ("ADD", "No active fact exists for this entity, attribute, and context; stored as current.", GREEN),
        ("CONFIRM", "Same value or less specific restatement; confidence rises only if the source is independent.", GREEN),
        ("REPLACE", "Newer or stronger claim beats existing fact; old fact moves to historical and dependents flag.", ACCENT),
        ("MODIFY", "New value refines an active one (e.g. 3.12 -> 3.12.4); old version kept as historical.", ACCENT),
        ("COEXIST", "Same attribute in a different context (e.g. staging vs global); both stay active.", TEXT_MUTED),
        ("REJECT", "Unverified source (trust <= 0.30) or large score gap (> 0.30); kept in audit log only.", RED),
        ("DISPUTE", "Comparable evidence, same-day tie, or tentative claim (conf <= 0.60); flagged for human review.", AMBER),
        ("BACKFILL", "Claim predates current belief and fills an earlier gap as historical without changing now.", TEXT_MUTED),
    ]
    cw, ch = Inches(2.78), Inches(2.35)
    for i, (act, desc, col_accent) in enumerate(decisions):
        c = i % 4
        r = i // 4
        add_card_text(s5, Inches(0.8 + c * 2.98), Inches(1.55 + r * 2.6),
                      cw, ch, act, desc, head_size=17, body_size=13,
                      head_color=col_accent, border_color=PANEL_BORDER)
    set_notes(s5, "Instead of only inserting or overwriting, MemoryMesh picks one of eight explicit actions. Every action saves a plain-English reason and trust scores, and even rejected rumors remain inspectable in the audit table.")

    # ------------------------------------------------------------------ Slide 6: Key features
    s6 = prs.slides.add_slide(blank)
    set_bg(s6)
    add_header(s6, "Key features",
               "Concrete mechanisms implemented across memorymesh/store.py, engine.py, entity.py, and trust.py.", 6)

    feats = [
        ("Bitemporal time travel", "Tracks valid_from/valid_to and recorded_at/superseded_at. as_of(valid_at, known_at) replays past beliefs."),
        ("Source trust & age decay", "9 source levels from rumor (0.25) to official_config (0.95). Old claims decay with a 180-day half-life."),
        ("Entity resolution", "Normalizes tokens, drops stop-words, and maps synonyms (srv -> server, db -> database, k8s -> kubernetes)."),
        ("Context isolation", "Separates global, production, and staging facts so environment-specific values coexist cleanly."),
        ("Dependency tracking", "depends_on links mark downstream facts needs_review whenever a parent fact is replaced or modified."),
        ("Human conflict review", "resolve(fact_id, keep) settles disputed and needs_review items and logs a resolve event."),
        ("Append-only audit log", "SQLite events table records every action, timestamp, source, affected_ids, and explanation."),
        ("Context-aware retrieval", "context_pack(entity, context) returns current facts, inherits global defaults, and flags warnings."),
    ]
    for i, (fh, fb) in enumerate(feats):
        c = i % 4
        r = i // 4
        add_card_text(s6, Inches(0.8 + c * 2.98), Inches(1.55 + r * 2.6),
                      Inches(2.78), Inches(2.35), fh, fb, head_size=15.5, body_size=12.5)
    set_notes(s6, "These eight capabilities work together. Bitemporal timestamps support time travel, source trust and half-life decay prevent rumor overwrites, dependency links catch downstream impact, and context_pack prepares clean facts for agents.")

    # ------------------------------------------------------------------ Slide 7: Architecture
    s7 = prs.slides.add_slide(blank)
    set_bg(s7)
    add_header(s7, "Architecture",
               "Layered Python design: Streamlit UI and FastAPI share the deterministic core and SQLite store.", 7)

    # Top layer: UI + API
    add_card_text(s7, Inches(0.8), Inches(1.52), Inches(5.6), Inches(1.32),
                  "Streamlit Web App (app.py + views/)",
                  "8 pages: Home, Guided demo, Add memory, Memory graph, Timeline, Ask & time travel, Conflicts & audit, Benchmark.",
                  head_size=15, body_size=12, border_color=ACCENT)
    add_card_text(s7, Inches(6.9), Inches(1.52), Inches(5.63), Inches(1.32),
                  "FastAPI Service (api.py)",
                  "10 endpoints: /ingest/text, /ingest/fact, /current, /history, /as_of, /context_pack, /conflicts, /events, /explain, /resolve.",
                  head_size=15, body_size=12, border_color=ACCENT)

    # Down arrows from UI & API to Store/Engine
    for cx in (Inches(3.55), Inches(9.65)):
        darr = s7.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, cx, Inches(2.9), Inches(0.32), Inches(0.32))
        darr.fill.solid()
        darr.fill.fore_color.rgb = ACCENT
        darr.line.fill.background()

    # Middle layer: MemoryStore + Engine + Gemini Extractor
    add_card_text(s7, Inches(0.8), Inches(3.28), Inches(3.8), Inches(1.75),
                  "Gemini Extractor (extractor.py)",
                  "Calls gemini-3.5-flash-lite (fallbacks: 3.7-flash, 3.8-flash). Extracts JSON claims only; offline Python regex fallback.",
                  head_size=15, body_size=12, border_color=AMBER)

    rarr = s7.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(4.7), Inches(4.0), Inches(0.34), Inches(0.30))
    rarr.fill.solid()
    rarr.fill.fore_color.rgb = ACCENT
    rarr.line.fill.background()

    add_card_text(s7, Inches(5.12), Inches(3.28), Inches(3.6), Inches(1.75),
                  "MemoryStore (store.py)",
                  "Normalizes entities/attributes, assigns trust (trust.py), applies decisions, flags dependents, serves as_of & context_pack.",
                  head_size=15, body_size=12, border_color=ACCENT)

    larr = s7.shapes.add_shape(MSO_SHAPE.LEFT_ARROW, Inches(8.8), Inches(4.0), Inches(0.34), Inches(0.30))
    larr.fill.solid()
    larr.fill.fore_color.rgb = ACCENT
    larr.line.fill.background()

    add_card_text(s7, Inches(9.22), Inches(3.28), Inches(3.31), Inches(1.75),
                  "Conflict Engine (engine.py)",
                  "Pure decide() function. Compares trust*confidence, age decay, context, and refinement. No DB calls.",
                  head_size=15, body_size=12, border_color=GREEN)

    darr2 = s7.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(6.76), Inches(5.1), Inches(0.32), Inches(0.32))
    darr2.fill.solid()
    darr2.fill.fore_color.rgb = ACCENT
    darr2.line.fill.background()

    add_card_text(s7, Inches(0.8), Inches(5.48), Inches(11.73), Inches(1.35),
                  "SQLite Store (facts + events tables)  &  Strict AI Boundary",
                  "Gemini only extracts claims from plain English. Every keep, replace, reject, and dispute decision is made by transparent rules in engine.py and persisted in SQLite.",
                  head_size=15, body_size=13, border_color=ACCENT)
    set_notes(s7, "Both the Streamlit app and the FastAPI service sit on top of MemoryStore. Gemini is confined to extractor.py for text parsing, while engine.py runs pure deterministic rules and SQLite stores facts and append-only events.")

    # ------------------------------------------------------------------ Slide 8: Live demo (01, 02, 03)
    s8 = prs.slides.add_slide(blank)
    set_bg(s8)
    add_header(s8, "Live demo: guided conflict walkthrough",
               "Real screenshots from the dark-theme Streamlit app stepping through conflicting inputs.", 8)

    s8_items = [
        ("01", "Home dashboard: 5 live status counters (2 current, 3 historical, 2 disputed, 1 needs review, 1 rejected) and Gemini model badge."),
        ("02", "Guided demo Step 4 (REPLACE): ticket moves Server A from 3.10 to 3.12 (0.56 vs decayed 0.18) and flags dependent fact [2]."),
        ("03", "Guided demo Step 5 (REJECT): #random chat rumor (trust 0.25) claiming 3.9 is rejected (0.20 vs 0.55); belief stays 3.12."),
    ]
    for i, (pref, cap) in enumerate(s8_items):
        add_screenshot_slot(s8, pref, Inches(0.65 + i * 4.08), Inches(1.55),
                            Inches(3.88), Inches(5.2), cap, missing, cap_size=12)
    set_notes(s8, "These three screenshots show the live app. On Home you see the five live counters and Gemini status. In Step 4, the ticket replaces 3.10 and flags fact 2 for review. In Step 5, a chat rumor is rejected and logged.")

    # ------------------------------------------------------------------ Slide 9: More screens (04, 05, 06, 07)
    s9 = prs.slides.add_slide(blank)
    set_bg(s9)
    add_header(s9, "More screens: graph, timeline, retrieval & review",
               "Every view reads directly from the SQLite facts and events tables.", 9)

    s9_items = [
        ("04", "Memory graph: Graphviz map colored by status with superseded-by and depends-on arrows."),
        ("05", "Timeline: Altair Gantt bars showing 3.8 backfill, 3.10 -> 3.12 -> 3.12.4 history, and 3.11 (staging)."),
        ("06", "Ask & time travel: Context-filtered belief lookup, Agent context pack table + JSON, and bitemporal queries."),
        ("07", "Conflicts & audit: Human review cards with Keep/Reject actions for #2 (needs_review) and #8/#9 (disputed)."),
    ]
    for i, (pref, cap) in enumerate(s9_items):
        c = i % 2
        r = i // 2
        add_screenshot_slot(s9, pref, Inches(0.75 + c * 6.0), Inches(1.42 + r * 2.82),
                            Inches(5.8), Inches(2.72), cap, missing, cap_size=11)
    set_notes(s9, "The remaining four screens expose the memory internals: the Graphviz status map, the Altair valid-time timeline, Ask & time travel with the Agent context pack, and the Conflicts & audit queue for human resolution.")

    # ------------------------------------------------------------------ Slide 10: Benchmark
    s10 = prs.slides.add_slide(blank)
    set_bg(s10)
    add_header(s10, "Benchmark: MemoryMesh vs naive baselines",
               f"{bench['total_cases']} generated conflict cases, {bench['total_queries']} questions (exact figures from benchmark_results.json).", 10)

    add_screenshot_slot(s10, "08", Inches(0.65), Inches(1.55), Inches(6.2), Inches(3.8),
                        "Benchmark view in the app showing 100% vs 12% vs 41% overall and per-scenario bars.",
                        missing, cap_size=11.5)

    # Native bar chart of overall exact numbers
    cdata = CategoryChartData()
    cdata.categories = ["MemoryMesh", "Last-write-wins", "Append-all"]
    cdata.add_series("Accuracy (%)", (
        round(bench["overall"]["MemoryMesh"] * 100, 1),
        round(bench["overall"]["Last-write-wins"] * 100, 1),
        round(bench["overall"]["Append-all"] * 100, 1),
    ))
    chart_frame = s10.shapes.add_chart(
        XL_CHART_TYPE.BAR_CLUSTERED, Inches(7.1), Inches(1.55), Inches(5.55), Inches(2.95), cdata
    )
    chart = chart_frame.chart
    chart.has_legend = False
    chart.has_title = True
    chart.chart_title.text_frame.text = "Overall accuracy across 85 questions (%)"
    ct_p = chart.chart_title.text_frame.paragraphs[0]
    ct_p.font.name = FONT
    ct_p.font.size = Pt(13)
    ct_p.font.bold = True
    ct_p.font.color.rgb = TEXT_LIGHT
    plot = chart.plots[0]
    plot.has_data_labels = True
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    plot.data_labels.number_format = '0.0"%"'
    plot.data_labels.font.name = FONT
    plot.data_labels.font.size = Pt(11)
    plot.data_labels.font.color.rgb = TEXT_LIGHT
    for idx_pt, col_rgb in enumerate((ACCENT, AMBER, RED)):
        pt = plot.series[0].points[idx_pt]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = col_rgb
    chart.category_axis.tick_labels.font.name = FONT
    chart.category_axis.tick_labels.font.size = Pt(11)
    chart.category_axis.tick_labels.font.color.rgb = TEXT_LIGHT
    chart.value_axis.maximum_scale = 115
    chart.value_axis.minimum_scale = 0
    chart.value_axis.tick_labels.font.name = FONT
    chart.value_axis.tick_labels.font.size = Pt(10)
    chart.value_axis.tick_labels.font.color.rgb = TEXT_MUTED

    add_card_text(
        s10, Inches(7.1), Inches(4.65), Inches(5.55), Inches(2.2),
        "Baselines & honest caveat",
        "Baselines: Append-all (11.8%) and Last-write-wins (41.2%), both given entity resolution and known-on filtering for free.\n"
        "Caveat: I wrote all 50 cases myself to test these capabilities. This is a self-made test, not an independent third-party benchmark.",
        head_size=14, body_size=11.5, head_color=AMBER, border_color=AMBER)
    set_notes(s10, "On 50 generated cases and 85 questions, MemoryMesh gets 100.0%, Last-write-wins gets 41.2%, and Append-all gets 11.8%. I want to be upfront: I wrote these 50 cases myself to test the exact features MemoryMesh targets, so it is a self-made benchmark.")

    # ------------------------------------------------------------------ Slide 11: Tools, AI & limitations
    s11 = prs.slides.add_slide(blank)
    set_bg(s11)
    add_header(s11, "Tools, AI disclosure and limitations",
               "Third-party stack, AI coding assistants used, and real limits documented in README.md.", 11)

    add_card_text(
        s11, Inches(0.8), Inches(1.55), Inches(5.7), Inches(5.2),
        "Technologies & AI development disclosure",
        "• Extraction: Google Gemini API (REST, gemini-3.5-flash-lite default)\n"
        "• Web UI & charts: Streamlit, pandas, Altair, Graphviz DOT\n"
        "• REST API & storage: FastAPI, Uvicorn, Pydantic, SQLite\n"
        "• Tests: pytest (58 passing tests) + httpx\n"
        "• AI assistants: I used Claude, Antigravity, and Google AI Studio during development; I reviewed and tested all code.",
        head_size=17, body_size=13.5, border_color=ACCENT)

    add_card_text(
        s11, Inches(6.83), Inches(1.55), Inches(5.7), Inches(5.2),
        "Known limitations (from README.md)",
        "• Updates from moderately weaker sources are flagged for human review (dispute) instead of auto-accepted.\n"
        "• Unverified rumors (trust <= 0.30) can never challenge trusted facts; hedged claims (conf <= 0.60) never auto-overwrite.\n"
        "• Entity resolution is rule-based token normalization, so uncommon aliases are not matched.\n"
        "• Source trust weights and 180-day decay are hand-set heuristics; rejected claims are not auto-promoted later.",
        head_size=17, body_size=13.5, head_color=AMBER, border_color=AMBER)
    set_notes(s11, "The project uses standard Python tools: Gemini for extraction, Streamlit and Altair for the UI, FastAPI and SQLite for persistence, and pytest for 58 automated tests. I used Claude, Antigravity, and Google AI Studio as coding assistants and reviewed the code myself. The right side lists the current limits honestly.")

    # ------------------------------------------------------------------ Slide 12: Impact & next steps
    s12 = prs.slides.add_slide(blank)
    set_bg(s12)
    add_header(s12, "Impact and next steps",
               "What MemoryMesh solves right now and where I would take it next.", 12)

    add_card_text(
        s12, Inches(0.8), Inches(1.6), Inches(5.7), Inches(4.85),
        "Practical value today",
        "• Prevents silent memory corruption: weak chat rumors are rejected while credible updates preserve old values as history.\n\n"
        "• Gives AI agents clean, context-aware memory via GET /context_pack with inherited global defaults and dispute warnings.\n\n"
        "• Leaves a full audit trail so teams can debug past beliefs using bitemporal as_of() queries.",
        head_size=18, body_size=14, head_color=GREEN, border_color=GREEN)

    add_card_text(
        s12, Inches(6.83), Inches(1.6), Inches(5.7), Inches(4.85),
        "Honest next steps",
        "• Entity index for scale: index normalized entity and context columns and enable SQLite WAL mode for concurrent API/UI writes.\n\n"
        "• LLM-assisted entity matching: fall back to embeddings or LLM matching when rule-based token normalization misses aliases.\n\n"
        "• Learned source trust: adjust per-source reliability from human resolve() decisions and promote corroborated rejects.",
        head_size=18, body_size=14, head_color=ACCENT, border_color=ACCENT)

    set_notes(s12, "In short, MemoryMesh gives agents and teams conflict-aware, explainable memory today without deleting history. Next steps are indexing SQLite for scale, adding LLM-assisted entity matching for harder aliases, and learning source trust from human review outcomes.")

    prs.save(str(OUT_PPTX))
    return OUT_PPTX, missing


def verify_deck(path: Path) -> None:
    prs = Presentation(str(path))
    print(f"Slides: {len(prs.slides)} (size {prs.slide_width.inches:.3f}x{prs.slide_height.inches:.3f} in)")
    warnings: list[str] = []
    for idx, slide in enumerate(prs.slides, start=1):
        title = "(no title)"
        for shp in slide.shapes:
            if shp.has_text_frame and shp.top < Inches(1.5) and shp.left < Inches(2.0):
                lines = shp.text_frame.text.strip().splitlines()
                if lines and lines[0]:
                    title = lines[0]
                    break
        print(f"  Slide {idx:2d}: {title}")

        # Check slide bounds and approximate text overflow per shape
        for shp in slide.shapes:
            right_in = (shp.left + shp.width) / 914400
            bottom_in = (shp.top + shp.height) / 914400
            if right_in > 13.34 or bottom_in > 7.51 or shp.left < 0 or shp.top < 0:
                warnings.append(f"Slide {idx}: shape out of bounds ({right_in:.2f}x{bottom_in:.2f})")

            if shp.has_text_frame:
                tf = shp.text_frame
                txt = tf.text.strip()
                if not txt:
                    continue
                w_in = max(0.2, (shp.width - tf.margin_left - tf.margin_right) / 914400)
                h_in = max(0.15, (shp.height - tf.margin_top - tf.margin_bottom) / 914400)
                est_h = 0.0
                for p in tf.paragraphs:
                    pt = 14.0
                    for r in p.runs:
                        if r.font.size:
                            pt = r.font.size.pt
                            break
                    chars_per_line = max(8, int((w_in * 72.0) / (pt * 0.52)))
                    lines = sum(max(1, math.ceil(len(seg) / chars_per_line))
                                for seg in (p.text or " ").split("\n"))
                    after_pt = p.space_after.pt if p.space_after else 2.0
                    est_h += (lines * pt * 1.28 + after_pt) / 72.0
                if est_h > h_in * 1.05:
                    warnings.append(
                        f"Slide {idx}: potential text overflow in '{txt[:40]}...' "
                        f"(est {est_h:.2f} in > box {h_in:.2f} in)")

    if warnings:
        print("WARNINGS:")
        for w in warnings:
            print(" ", w)
    else:
        print("OVERFLOW CHECK: 0 warnings (all text boxes fit within bounds).")


if __name__ == "__main__":
    out, missing = build()
    print("Built:", out)
    print("Missing screenshots:", missing if missing else "None")
    verify_deck(out)
