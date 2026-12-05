from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pathlib import Path

OUT = Path(r"D:\Users\jntm1-2\Documents\deepseek-harness\default-workspace\Shark-en-port\port\docs\Shark-en-port-workflow.pptx")

NAVY = RGBColor(11, 27, 43)
TEAL = RGBColor(54, 214, 196)
TEAL_DARK = RGBColor(24, 130, 125)
CREAM = RGBColor(255, 249, 238)
WHITE = RGBColor(255, 255, 255)
GRAY = RGBColor(91, 103, 112)
LGRAY = RGBColor(232, 237, 240)
AMBER = RGBColor(255, 183, 77)
AMBER_L = RGBColor(255, 243, 224)
GREEN = RGBColor(46, 160, 120)
GREEN_L = RGBColor(226, 247, 239)
RED = RGBColor(196, 74, 74)
RED_L = RGBColor(251, 231, 231)
FONT = "Yu Gothic"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)


def add_text(slide, x, y, w, h, text, size=18, color=NAVY, bold=False, align=PP_ALIGN.LEFT, font=FONT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def add_box(slide, x, y, w, h, text, fill=WHITE, line=TEAL_DARK, size=12, color=NAVY, bold=False, shape=MSO_SHAPE.ROUNDED_RECTANGLE, align=PP_ALIGN.CENTER):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.color.rgb = line
    shp.line.width = Pt(1.4)
    tf = shp.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.08)
    tf.margin_right = Inches(0.08)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    for idx, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        r.font.name = FONT
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
    return shp


def add_circle(slide, x, y, d, text, fill=NAVY, color=WHITE, size=12):
    shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.color.rgb = fill
    tf = shp.text_frame
    tf.clear()
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.color.rgb = color


def add_arrow(slide, x, y, w, h, color=TEAL_DARK, direction="right"):
    shape = {"right": MSO_SHAPE.RIGHT_ARROW, "left": MSO_SHAPE.LEFT_ARROW, "down": MSO_SHAPE.DOWN_ARROW}[direction]
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()


def add_title(slide, title, kicker=None):
    add_text(slide, 0.55, 0.30, 12.2, 0.55, title, 27, NAVY, True)
    if kicker:
        add_text(slide, 0.58, 0.90, 12.0, 0.35, kicker, 11, GRAY)
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.22), Inches(1.25), Inches(0.05))
    line.fill.solid(); line.fill.fore_color.rgb = TEAL; line.line.fill.background()


def bg(slide, color=CREAM):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    shp.fill.solid(); shp.fill.fore_color.rgb = color; shp.line.fill.background()
    slide.shapes._spTree.remove(shp._element)
    slide.shapes._spTree.insert(2, shp._element)


def footer(slide, text):
    add_text(slide, 0.55, 7.10, 12.2, 0.25, text, 9, GRAY)


# Slide 1: title
s = prs.slides.add_slide(prs.slide_layouts[6])
bg(s, NAVY)
add_text(s, 0.8, 1.55, 11.8, 0.7, "Shark-en-port", 44, WHITE, True)
add_text(s, 0.85, 2.35, 11.5, 0.5, "PC port workflow / Phase 2-A", 24, TEAL, True)
add_text(s, 0.85, 3.15, 10.8, 0.8, "boot.img / OTA から profile を作り、既知 profile と照合して、\nPC 上で APK をビルドし、実機 3/3 まで導く流れ", 15, RGBColor(215, 225, 230))
add_box(s, 0.85, 4.55, 4.4, 0.62, "PC が解析・差分・patch・build・ログ判定", fill=RGBColor(18, 44, 62), line=TEAL, size=12, color=WHITE)
add_box(s, 5.55, 4.55, 3.9, 0.62, "人が One-click / 再起動", fill=RGBColor(18, 44, 62), line=AMBER, size=12, color=WHITE)
add_text(s, 0.85, 6.65, 11.6, 0.3, "2026-12-05  /  Shark-en-port", 10, RGBColor(150, 170, 180))
s.notes_slide.notes_text_frame.text = "Shark-en-port の PC 側フロー。解析からビルド、実機検証までを、PC と人間の担当に分けて説明する。"

# Slide 2: 7 steps
s = prs.slides.add_slide(prs.slide_layouts[6])
bg(s)
add_title(s, "全体像：7ステップ", "PC が自動化する部分と、人が担当する部分")
add_text(s, 0.55, 1.55, 1.2, 0.3, "PC", 12, TEAL_DARK, True)
add_text(s, 0.55, 4.35, 1.2, 0.3, "人 / 端末", 12, AMBER, True)
steps = [
    ("1", "入力解析", "boot.img / OTA"),
    ("2", "derive", "offsets / sites"),
    ("3", "compare", "baseline"),
    ("4", "classify", "exact / same / diff"),
    ("5", "patch", "mapping / native"),
    ("6", "build", "APK"),
    ("7", "verify-log", "3/3 判定"),
]
x0 = 1.55; w = 1.52; gap = 0.13; y_pc = 1.85; y_h = 4.65
for i, (n, name, sub) in enumerate(steps):
    x = x0 + i * (w + gap)
    add_circle(s, x + w/2 - 0.15, 1.38, 0.30, n, NAVY, WHITE, 10)
    add_box(s, x, y_pc, w, 1.18, f"{name}\n{sub}", WHITE, TEAL_DARK, 10)
    if i < len(steps)-1:
        add_arrow(s, x + w + 0.015, y_pc + 0.49, gap - 0.03, 0.20, TEAL_DARK, "right")
human = {
    0: ("OTA / boot.img", AMBER_L),
    4: ("必要なら repo を用意", AMBER_L),
    5: ("端末を USB 接続", AMBER_L),
    6: ("One-click / 再起動\nLogs export", AMBER_L),
}
for i, (label, fill) in human.items():
    x = x0 + i * (w + gap)
    add_box(s, x, y_h, w, 0.95, label, fill, AMBER, 9)
# dashed vertical guides
for i in (0, 4, 5, 6):
    x = x0 + i * (w + gap) + w/2
    conn = s.shapes.add_connector(1, Inches(x), Inches(3.10), Inches(x), Inches(4.55))
    conn.line.color.rgb = RGBColor(190, 200, 206)
    conn.line.width = Pt(1)
    conn.line.dash_style = 4
footer(s, "1 は人が用意し、PC が解析する。5〜7 は人の操作と PC の処理が交互に進む。")
s.notes_slide.notes_text_frame.text = "7ステップの全体像。PC は 1 の解析から 7 のログ判定まで担当するが、5〜7 では人が OTA を用意し、端末を接続し、One-click と再起動を行う。"

# Slide 3: branch
s = prs.slides.add_slide(prs.slide_layouts[6])
bg(s)
add_title(s, "分岐：profile の一致度で次の作業が変わる", "pipeline の classification")
add_box(s, 5.15, 1.45, 3.0, 0.62, "shark-port pipeline", WHITE, TEAL_DARK, 12)
d = s.shapes.add_shape(MSO_SHAPE.DIAMOND, Inches(5.55), Inches(2.35), Inches(2.2), Inches(0.95))
d.fill.solid(); d.fill.fore_color.rgb = NAVY; d.line.color.rgb = NAVY
tf = d.text_frame; tf.clear(); tf.vertical_anchor = MSO_ANCHOR.MIDDLE
p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
r = p.add_run(); r.text = "一致度"; r.font.name = FONT; r.font.size = Pt(12); r.font.bold = True; r.font.color.rgb = WHITE
for x in (2.2, 5.6, 9.0):
    add_arrow(s, x, 3.48, 0.45, 0.55, GRAY, "down")
items = [
    (0.9, "exact", "全項目一致", GREEN_L, GREEN, "mapping を追加\n（--apply）", "build"),
    (4.9, "same-layout", "BTF は同じ\nsites/data が違う", AMBER_L, AMBER, "K61269/K61258 は自動\nK66118/K61821 は手動", "build"),
    (8.9, "different-layout", "BTF layout が違う", RED_L, RED, "engine / profile の\n設計が必要", "stop"),
]
for x, name, desc, fill, line, action, _ in items:
    add_box(s, x, 4.15, 3.45, 0.72, name, fill, line, 14, line, True)
    add_text(s, x + 0.08, 4.95, 3.3, 0.55, desc, 10, NAVY)
    add_box(s, x, 5.55, 3.45, 0.75, action, WHITE, line, 10)
add_text(s, 0.9, 6.55, 11.4, 0.3, "exact / same-layout は build へ。different-layout は停止して設計レビュー。", 10, GRAY)
footer(s, "exact は mapping 自動。same-layout は K61269/K61258 を自動、K66118/K61821 は手動。")
s.notes_slide.notes_text_frame.text = "分類は exact / same-layout / different-layout の3つ。exact だけが mapping の自動 patch 対象。same-layout は native profile の追加、different-layout は設計レビューに進む。"

# Slide 4: 3/3 loop
s = prs.slides.add_slide(prs.slide_layouts[6])
bg(s)
add_title(s, "実機 3/3：PC 補助ループ", "PC が install / 起動 / ログ回収 / 判定。人は One-click と再起動")
loop = [
    ("PC", "install\nlaunch", TEAL),
    ("人", "One-click", AMBER),
    ("人", "再起動", AMBER),
    ("PC", "pull-logs", TEAL),
    ("PC", "verify-log", TEAL),
]
x0 = 0.55; w = 2.05; gap = 0.55; y = 2.35
for i, (who, text, color) in enumerate(loop):
    x = x0 + i * (w + gap)
    add_box(s, x, y, w, 1.05, text, WHITE, color, 12)
    add_text(s, x, y - 0.32, w, 0.25, who, 9, color, True, PP_ALIGN.CENTER)
    if i < len(loop)-1:
        add_arrow(s, x + w + 0.06, y + 0.40, gap - 0.12, 0.24, GRAY, "right")
# decision
add_box(s, 9.05, 4.15, 2.4, 0.7, "3/3 ?", WHITE, NAVY, 14, NAVY, True)
add_arrow(s, 10.25, 3.45, 0.28, 0.65, GRAY, "down")
add_box(s, 9.05, 5.25, 2.4, 0.7, "stable candidate", GREEN_L, GREEN, 12, GREEN, True)
add_text(s, 8.9, 6.15, 2.8, 0.3, "3回連続の clean boot", 10, GRAY)
# no loop back
add_arrow(s, 0.55, 6.35, 12.0, 0.28, RED, "left")
add_text(s, 5.0, 6.02, 4.0, 0.3, "未達なら次の clean boot へ", 10, RED)
footer(s, "タップと再起動は人。PC は接続・install・ログ回収・判定を担当。")
s.notes_slide.notes_text_frame.text = "実機検証のループ。PC が install と起動、ログ回収、verify-log を担当し、人は One-click と再起動を行う。3/3 なら stable candidate。"

# Slide 5: status table
s = prs.slides.add_slide(prs.slide_layouts[6])
bg(s)
add_title(s, "現在の実装状況", "2026-12-05 / Phase 1 + Phase 2-A")
rows = [
    ("1", "入力の用意", "手動（boot.img / OTA）", "手動"),
    ("2", "derive", "shark-port derive", "実装済み"),
    ("3", "compare", "shark-port compare / pipeline", "実装済み"),
    ("4", "差分分類", "pipeline report", "実装済み"),
    ("5", "mapping / native", "--apply / --apply-native", "一部（K61269/K61258）"),
    ("6", "APK build", "pipeline --build", "実装済み"),
    ("7", "3/3", "device + verify-log", "一部（実機未接続）"),
]
table_shape = s.shapes.add_table(len(rows)+1, 4, Inches(0.55), Inches(1.55), Inches(12.2), Inches(4.8))
table = table_shape.table
table.columns[0].width = Inches(0.7)
table.columns[1].width = Inches(2.4)
table.columns[2].width = Inches(6.3)
table.columns[3].width = Inches(2.8)
headers = ["#", "ステップ", "PC コマンド / 内容", "状態"]
for j, h in enumerate(headers):
    cell = table.cell(0, j)
    cell.text = h
    cell.fill.solid(); cell.fill.fore_color.rgb = NAVY
    for p in cell.text_frame.paragraphs:
        p.font.name = FONT; p.font.size = Pt(11); p.font.bold = True; p.font.color.rgb = WHITE
for i, row in enumerate(rows, start=1):
    for j, val in enumerate(row):
        cell = table.cell(i, j)
        cell.text = val
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.fill.solid(); cell.fill.fore_color.rgb = WHITE if i % 2 else LGRAY
        for p in cell.text_frame.paragraphs:
            p.font.name = FONT; p.font.size = Pt(10); p.font.color.rgb = NAVY
add_text(s, 0.55, 6.55, 12.0, 0.35, "次の実装候補: K66118 / K61821 native profile patch / ADB ログ回収の統合", 11, TEAL_DARK, True)
footer(s, "exact mapping と K61269/K61258 native patch は自動。3/3 は PC 補助。")
s.notes_slide.notes_text_frame.text = "現状の実装状況。derive / compare / classify / build / verify-log は実装済み。exact の mapping patch は可能だが、same-layout の native patch はこれから。3/3 は PC 補助。"

# Slide 6: boundary / next
s = prs.slides.add_slide(prs.slide_layouts[6])
bg(s)
add_title(s, "PC と人の境界 / 次の実装", "「PC で完結」の範囲を明確にする")
add_box(s, 0.55, 1.55, 3.85, 0.55, "PC がやること", TEAL, TEAL, 14, NAVY, True)
pc = ["入力解析 / derive", "baseline compare / 差分", "exact mapping patch", "APK build", "ログ回収 / 3/3 判定"]
for i, text in enumerate(pc):
    add_box(s, 0.55, 2.25 + i*0.62, 3.85, 0.48, "• " + text, WHITE, TEAL_DARK, 11)
add_box(s, 4.75, 1.55, 3.75, 0.55, "人がやること", AMBER, AMBER, 14, NAVY, True)
human = ["OTA / boot.img を用意", "端末を USB 接続", "One-click を押す", "端末を再起動", "Logs を export"]
for i, text in enumerate(human):
    add_box(s, 4.75, 2.25 + i*0.62, 3.75, 0.48, "• " + text, AMBER_L, AMBER, 11)
add_box(s, 8.80, 1.55, 3.9, 0.55, "まだ自動化しない", RED, RED, 14, WHITE, True)
nots = ["未知 engine / 新 exploit", "K66118 / K61821 native patch", "完全自動 3/3（UI 操作）"]
for i, text in enumerate(nots):
    add_box(s, 8.80, 2.25 + i*0.62, 3.9, 0.48, "• " + text, RED_L, RED, 11)
add_box(s, 0.55, 5.85, 12.15, 0.75, "次の実装: K66118 / K61821 native patch と、ADB ログ回収の pipeline 統合", WHITE, TEAL_DARK, 12, NAVY, True)
footer(s, "完全自動 3/3 は UI Automator 依存で壊れやすいため、PC 補助を採用。")
s.notes_slide.notes_text_frame.text = "PC と人の境界。PC は解析、patch、build、ログ判定。人は OTA 用意、接続、One-click、再起動、Logs export。未知 engine と完全自動 UI 操作は対象外。"

# Slide 7: one-line runbook
s = prs.slides.add_slide(prs.slide_layouts[6])
bg(s)
add_title(s, "実際のコマンド例", "1つの候補を PC で build し、実機で 3/3 まで")
cmds = [
    ("1. derive + compare", "shark-port pipeline boot.img --baseline baselines/k61269-g242.json --report report.json"),
    ("2. exact なら mapping", "shark-port pipeline boot.img --baseline ... --repo ../Shark-en --apply"),
    ("3. build", "shark-port pipeline boot.img --baseline ... --repo ../Shark-en-port --build"),
    ("4. install / launch", "shark-port device install app-debug.apk\nshark-port device launch"),
    ("5. 3/3 判定", "shark-port device pull-logs --out logs/boot1\nshark-port verify-log logs/boot1/*.txt logs/boot2/*.txt logs/boot3/*.txt"),
]
y = 1.55
for title, cmd in cmds:
    add_text(s, 0.55, y, 2.2, 0.4, title, 11, TEAL_DARK, True)
    add_box(s, 2.65, y - 0.08, 10.0, 0.78 if "\n" in cmd else 0.55, cmd, WHITE, LGRAY, 9, align=PP_ALIGN.LEFT)
    y += 1.05
add_text(s, 0.55, 6.75, 12.0, 0.3, "詳細: port/docs/PC-WORKFLOW.md", 10, GRAY)
footer(s, "コマンドは PC 側。端末接続と One-click / 再起動だけ人が担当。")
s.notes_slide.notes_text_frame.text = "実際のコマンド例。pipeline で解析から build まで進め、device と verify-log で実機 3/3 を補助する。"

prs.save(OUT)
print(OUT)
print("slides", len(prs.slides))
