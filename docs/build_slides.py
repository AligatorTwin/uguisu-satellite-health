"""Build the UGUISU pitch deck."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
OUT = HERE / "uguisu-pitch.pptx"
DIAGRAM = HERE / "er-diagram-simple.png"

NAVY = RGBColor(15, 23, 42)
TEAL = RGBColor(13, 148, 136)
LIGHT = RGBColor(241, 245, 249)
WHITE = RGBColor(255, 255, 255)
GRAY = RGBColor(71, 85, 105)
ORANGE = RGBColor(234, 88, 12)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)


def fill_background(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_text(slide, text, left, top, width, height, size, color, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    run = paragraph.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = "Segoe UI"
    return box


def add_footer(slide, number):
    add_text(slide, "UGUISU  ·  Databases 2026", 0.5, 7.05, 6, 0.3, 10, GRAY)
    add_text(slide, str(number), 12.5, 7.05, 0.4, 0.3, 10, GRAY, align=PP_ALIGN.RIGHT)


def add_content_slide(title, bullets, number, accent=TEAL):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill_background(slide, WHITE)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.18))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()
    add_text(slide, title, 0.6, 0.45, 12.1, 0.8, 30, NAVY, bold=True)
    body = slide.shapes.add_textbox(Inches(0.8), Inches(1.45), Inches(11.8), Inches(5.3))
    frame = body.text_frame
    frame.word_wrap = True
    for index, bullet in enumerate(bullets):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.space_after = Pt(14)
        paragraph.level = 0
        run = paragraph.add_run()
        run.text = "•  " + bullet
        run.font.size = Pt(22)
        run.font.color.rgb = NAVY
        run.font.name = "Segoe UI"
    add_footer(slide, number)
    return slide


def add_table_slide(title, headers, rows, number, font_size=16, height=5.2):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill_background(slide, WHITE)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.18))
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()
    add_text(slide, title, 0.6, 0.45, 12.1, 0.8, 30, NAVY, bold=True)

    left, top, width = 0.8, 1.5, 11.7
    table_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = table_shape.table
    for column, header in enumerate(headers):
        cell = table.cell(0, column)
        cell.text = header
        cell.fill.solid()
        cell.fill.fore_color.rgb = TEAL
        for paragraph in cell.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.size = Pt(font_size)
                run.font.bold = True
                run.font.color.rgb = WHITE
                run.font.name = "Segoe UI"
    for row_index, row in enumerate(rows, start=1):
        for column, value in enumerate(row):
            cell = table.cell(row_index, column)
            cell.text = str(value)
            cell.fill.solid()
            cell.fill.fore_color.rgb = LIGHT if row_index % 2 else WHITE
            for paragraph in cell.text_frame.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(font_size)
                    run.font.color.rgb = NAVY
                    run.font.name = "Segoe UI"
    add_footer(slide, number)
    return slide


def add_flow_slide(number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill_background(slide, WHITE)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.18))
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()
    add_text(slide, "From workbook to operator", 0.6, 0.45, 12.1, 0.8, 30, NAVY, bold=True)

    labels = ["Excel\ntelemetry", "ingest.py", "cleaned\nCSV", "SQLite\n+ views", "Streamlit\ndashboard"]
    widths = [1.9, 1.7, 1.7, 1.9, 2.0]
    x = 0.7
    for label, box_width in zip(labels, widths):
        box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(2.0), Inches(box_width), Inches(1.3))
        box.fill.solid()
        box.fill.fore_color.rgb = LIGHT
        box.line.color.rgb = TEAL
        box.line.width = Pt(2)
        frame = box.text_frame
        frame.text = label
        for paragraph in frame.paragraphs:
            paragraph.alignment = PP_ALIGN.CENTER
            for run in paragraph.runs:
                run.font.size = Pt(15)
                run.font.bold = True
                run.font.color.rgb = NAVY
                run.font.name = "Segoe UI"
        if x > 0.7:
            arrow = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x - 0.42), Inches(2.48), Inches(0.34), Inches(0.34))
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = TEAL
            arrow.line.fill.background()
        x += box_width + 0.5

    add_text(slide, "Incident workflow", 0.8, 4.2, 4, 0.5, 18, NAVY, bold=True)
    steps = ["detected", "assigned", "investigating", "resolved"]
    x = 0.8
    for step in steps:
        box = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(x), Inches(4.9), Inches(2.5), Inches(0.9))
        box.fill.solid()
        box.fill.fore_color.rgb = TEAL
        box.line.fill.background()
        frame = box.text_frame
        frame.text = step
        frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        for run in frame.paragraphs[0].runs:
            run.font.size = Pt(15)
            run.font.bold = True
            run.font.color.rgb = WHITE
            run.font.name = "Segoe UI"
        x += 2.2

    add_text(slide, "16,300 readings  ·  3 sessions  ·  5 panels  ·  20 incidents", 0.8, 6.25, 11.8, 0.5, 16, GRAY)
    add_footer(slide, number)
    return slide


def add_diagram_slide(number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill_background(slide, WHITE)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.18))
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()
    add_text(slide, "Database design", 0.6, 0.35, 6, 0.7, 28, NAVY, bold=True)
    slide.shapes.add_picture(str(DIAGRAM), Inches(0.55), Inches(1.15), height=Inches(6.1))
    points = [
        "measurement_sessions → panel_readings",
        "PK: session_date + panel_id + elapsed_seconds",
        "type2_group_register → incidents",
        "operators → incidents and events",
        "incidents → incident_events",
        "Composite keys, foreign keys, status trigger",
    ]
    add_text(slide, "\n".join("•  " + point for point in points), 6.1, 1.5, 6.7, 4.8, 18, NAVY)
    add_footer(slide, number)
    return slide


def add_title_slide():
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill_background(slide, NAVY)
    add_text(slide, "UGUISU", 0.8, 1.5, 11.8, 1.0, 54, TEAL, bold=True)
    add_text(slide, "Satellite health monitoring", 0.8, 2.5, 11.8, 0.9, 40, WHITE, bold=True)
    add_text(
        slide,
        "Real CubeSat telemetry  ·  SQL anomaly detection  ·  incident workflow  ·  live dashboard",
        0.8,
        3.6,
        11.8,
        0.6,
        20,
        LIGHT,
    )
    add_text(slide, "Databases 2026  ·  Final Project", 0.8, 5.4, 8, 0.5, 16, LIGHT)
    add_text(
        slide,
        "Asim Arman Erdogan  ·  Habiba Darwish  ·  Asmin Metin  ·  Gülnisa Koçu\nYara Ajak  ·  Muhammad Ajak  ·  Muhammad Ubaid Ur Rehman",
        0.8,
        6.0,
        11.8,
        0.8,
        13,
        LIGHT,
    )
    return slide


add_title_slide()
add_content_slide(
    "The problem: normal voltage, dead current",
    [
        "UGUISU is a 1U CubeSat: 10 × 10 × 10 cm, five solar panels",
        "One panel has a damaged cell: voltage looks normal, current collapses",
        "Power = voltage × current, so the panel produces almost no power",
        "Eclipses also drop current — a simple low-current alarm false-alarms every orbit",
        "Question: catch the damaged cell without drowning the operator",
    ],
    2,
)
add_flow_slide(3)
add_content_slide(
    "Three live stories",
    [
        "Shimo, mission operator: 7 unresolved critical incidents, assigns one",
        "Systems engineer: opens +Y, sees the flagged pattern, resolves the incident",
        "Analyst: +X has zero flags, +Y has 553 in the same session",
        "Live through the dashboard; the terminal is only for status changes",
    ],
    4,
)
add_diagram_slide(5)
add_content_slide(
    "The Type 2 rule in SQL",
    [
        "Three consecutive samples, 5 seconds apart",
        "All three voltages between 2,000 and 3,000 mV",
        "Middle current below 50 mA",
        "LAG and LEAD window functions over each session and panel",
        "Status: flagged, conditions_not_met, not_evaluable",
        "Eclipses fail the voltage window, so they do not raise an alarm",
    ],
    6,
)
add_table_slide(
    "Evidence",
    ["Result", "Value"],
    [
        ("Source readings", "16,300"),
        ("Flagged readings (full database)", "1,758"),
        ("Flagged readings (validated scope)", "1,743"),
        ("Detected groups", "25"),
        ("Incidents", "20 (7 critical)"),
        ("Integrity checks", "4 / 4 pass"),
        ("Injection test", "pass"),
        ("Index used", "sqlite_autoindex_panel_readings_1"),
    ],
    7,
    font_size=15,
)
add_table_slide(
    "Team and roles",
    ["Role", "Owner"],
    [
        ("Product owner and repository", "Asim Arman Erdogan"),
        ("Data engineering", "Asmin Metin"),
        ("SQL and anomaly validation", "Habiba Darwish"),
        ("Database and incident workflow", "Muhammad Ubaid Ur Rehman"),
        ("Dashboard and interface", "Gülnisa Koçu"),
        ("Presentation coordinator", "Yara Ajak"),
        ("Demo operator and Q&A", "Muhammad Ajak"),
    ],
    8,
    font_size=16,
)
add_table_slide(
    "Cut list and next steps",
    ["Cut", "Why"],
    [
        ("RAAVANA, a second satellite", "Real failure data, no time to validate"),
        ("Machine learning", "Deterministic rule is explainable and validated"),
        ("Live ingestion", "Historical dataset; no ground station"),
        ("Editable dashboard incidents", "Read-only v1; CLI is the write path"),
        ("100k simulated readings", "Real data: 16,300 readings, 20 incidents"),
    ],
    9,
    font_size=15,
    height=4.4,
)
add_text(
    prs.slides[-1],
    "Next: RAAVANA  ·  editable incidents  ·  live ingestion  ·  investigate 4.66 mA",
    0.8,
    6.2,
    11.8,
    0.35,
    12,
    GRAY,
)
slide = prs.slides.add_slide(prs.slide_layouts[6])
fill_background(slide, NAVY)
add_text(slide, "One real satellite.", 0.8, 1.7, 11.8, 0.8, 40, WHITE, bold=True)
add_text(slide, "One validated rule. One operator workflow.", 0.8, 2.6, 11.8, 0.8, 30, TEAL, bold=True)
add_text(slide, "github.com/AligatorTwin/uguisu-satellite-health", 0.8, 4.5, 11.8, 0.5, 18, LIGHT)
add_text(slide, "docs/evidence.md  ·  docs/er-diagram.md  ·  docs/pitch-playbook.md", 0.8, 5.1, 11.8, 0.5, 16, LIGHT)

prs.save(OUT)
print(f"Wrote {OUT}")
print(f"Slides: {len(prs.slides)}")
