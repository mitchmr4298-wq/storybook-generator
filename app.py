import io
import json
import random
import string
import streamlit as st
from google import genai
from svglib.svglib import svg2rlg
from reportlab.graphics import renderPDF
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.utils import simpleSplit

st.set_page_config(page_title="Custom Storybook PDF Factory", page_icon="📚")
st.title("📚 Custom Storybook & Coloring PDF Factory")
st.caption("Para sa Gumroad, Raket.ph & Etsy Digital Products")

api_key = st.text_input("🔑 Google Gemini API Key (Libre sa Google AI Studio):", type="password")

col1, col2 = st.columns(2)
with col1:
    child_name = st.text_input("Ngalan sa Bata:", value="Lucas")
    age = st.number_input("Edad:", min_value=2, max_value=12, value=6)
with col2:
    language = st.selectbox("Pinulongan (Language):", ["English (Gumroad / Etsy)", "Tagalog (Raket.ph)"])
    theme = st.selectbox("Tema sa Estorya:", [
        "Dinosaurs & Prehistoric Jungle",
        "Outer Space & Friendly Aliens",
        "Magical Forest & Talking Animals",
        "Ocean Mermaids & Sea Creatures",
        "Superheroes & Kindness",
        "Princesses, Knights & Dragons"
    ])

moral = st.text_input("Moral Lesson:", value="Being brave, kind, and helping others")
author_name = st.text_input("Brand / Author Name sa Cover:", value="Little Wonders Press")

def generate_story_and_svgs(client, name, child_age, story_theme, lesson, lang):
    lang_inst = "Write in simple, engaging English suitable for a children's bedtime storybook." if "English" in lang else "Isulat sa simple, magaan, at nakakaaliw na Tagalog na pambata."
    
    prompt = f"""
    Create a heartwarming 5-chapter children's storybook & coloring book starring a {child_age}-year-old child named {name}.
    Theme: {story_theme}
    Moral Lesson: {lesson}
    {lang_inst}

    Return ONLY a valid JSON object with two keys:
    1. "cover_svg": A detailed, cute children's coloring book vector illustration in valid SVG format (viewBox="0 0 400 260", width="400", height="260") depicting the main theme ({story_theme}). Use ONLY stroke="black" stroke-width="2.5" fill="white" on simple geometric paths, circles, ellipses, and curves so kids can color inside the shapes. NO text elements, NO gradients, NO grey fills.
    2. "chapters": An array of 5 objects, each with:
       - "title": short chapter title without 'Chapter 1:' prefix (max 35 chars)
       - "story": 2 engaging paragraphs (90 to 120 words total)
       - "svg": A cute, clear children's coloring book illustration in valid SVG format (viewBox="0 0 400 220", width="400", height="220") matching that chapter's scene. Use ONLY stroke="black" stroke-width="2.5" fill="white" on clean shapes/paths so kids can easily color it. NO text elements, NO dark fills.
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )
    return json.loads(response.text.strip())

def draw_svg_in_box(c, svg_code, box_x, box_y, box_w, box_h):
    try:
        if not svg_code or "<svg" not in svg_code:
            return False
        svg_io = io.BytesIO(svg_code.encode("utf-8"))
        drawing = svg2rlg(svg_io)
        if not drawing or drawing.width <= 0 or drawing.height <= 0:
            return False
        scale_x = (box_w - 16) / drawing.width
        scale_y = (box_h - 16) / drawing.height
        scale = min(scale_x, scale_y)
        drawing.width *= scale
        drawing.height *= scale
        drawing.scale(scale, scale)
        draw_x = box_x + (box_w - drawing.width) / 2
        draw_y = box_y + (box_h - drawing.height) / 2
        renderPDF.draw(drawing, c, draw_x, draw_y)
        return True
    except Exception:
        return False

def build_pdf(name, child_age, story_theme, author, book_data, lang):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    chapters = book_data.get("chapters", [])[:5]
    cover_svg = book_data.get("cover_svg", "")

    # --- PAGE 1: COVER PAGE WITH VECTOR COLORING ART ---
    c.setFillColor(colors.white)
    c.rect(0, 0, width, height, fill=1, stroke=0)
    c.setStrokeColor(colors.HexColor("#1e3a8a"))
    c.setLineWidth(6)
    c.rect(28, 28, width - 56, height - 56, fill=0, stroke=1)
    c.setStrokeColor(colors.HexColor("#f59e0b"))
    c.setLineWidth(2)
    c.rect(36, 36, width - 72, height - 72, fill=0, stroke=1)

    c.setFillColor(colors.HexColor("#1e3a8a"))
    c.setFont("Helvetica-Bold", 24)
    title_top = "THE MAGICAL ADVENTURE OF" if "English" in lang else "ANG MAHIWAGANG KWENTO NI"
    c.drawCentredString(width / 2, height - 105, title_top)

    c.setFillColor(colors.HexColor("#d97706"))
    c.setFont("Helvetica-Bold", 46)
    c.drawCentredString(width / 2, height - 160, name.upper())

    c.setFillColor(colors.HexColor("#334155"))
    c.setFont("Helvetica-BoldOblique", 16)
    c.drawCentredString(width / 2, height - 195, f"A {story_theme} Story & Coloring Book")

    cov_x, cov_y, cov_w, cov_h = 70, height - 620, width - 140, 390
    c.setStrokeColor(colors.black)
    c.setLineWidth(2)
    c.rect(cov_x, cov_y, cov_w, cov_h, fill=0, stroke=1)
    draw_svg_in_box(c, cover_svg, cov_x, cov_y, cov_w, cov_h)

    c.setFillColor(colors.HexColor("#1e3a8a"))
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(width / 2, 115, f"SPECIALLY CREATED FOR AGE {child_age}")
    c.setFillColor(colors.HexColor("#64748b"))
    c.setFont("Helvetica", 13)
    c.drawCentredString(width / 2, 75, f"Published by {author}")
    c.showPage()

    # --- STORY + COLORING CHAPTER PAGES ---
    for idx, chap in enumerate(chapters, start=1):
        chap_title = str(chap.get("title", f"Part {idx}")).strip()
        body_text = str(chap.get("story", "")).strip()
        chap_svg = str(chap.get("svg", "")).strip()

        c.setFillColor(colors.white)
        c.rect(0, 0, width, height, fill=1, stroke=0)
        c.setStrokeColor(colors.HexColor("#f59e0b"))
        c.setLineWidth(3)
        c.rect(35, 35, width - 70, height - 70, fill=0, stroke=1)

        c.setFillColor(colors.HexColor("#b45309"))
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(width / 2, height - 75, f"CHAPTER {idx}")

        c.setFillColor(colors.HexColor("#1e293b"))
        c.setFont("Helvetica-Bold", 22)
        c.drawCentredString(width / 2, height - 108, chap_title[:42])

        box_x, box_y, box_w, box_h = 70, height - 385, width - 140, 250
        c.setFillColor(colors.white)
        c.setStrokeColor(colors.black)
        c.setLineWidth(2)
        c.rect(box_x, box_y, box_w, box_h, fill=1, stroke=1)

        ok = draw_svg_in_box(c, chap_svg, box_x, box_y, box_w, box_h)
        if not ok:
            c.setFillColor(colors.HexColor("#64748b"))
            c.setFont("Helvetica-Oblique", 11)
            c.drawCentredString(width / 2, box_y + (box_h / 2), f"[ Color & Draw: {chap_title} ]")

        c.setFillColor(colors.black)
        c.setFont("Helvetica", 15)
        y_pos = height - 425
        for para in body_text.splitlines():
            para = para.strip()
            if not para:
                continue
            wrapped = simpleSplit(para, "Helvetica", 15, width - 140)
            for wline in wrapped:
                if y_pos < 75:
                    break
                c.drawString(70, y_pos, wline)
                y_pos -= 24
            y_pos -= 12

        c.setFont("Helvetica", 10)
        c.setFillColor(colors.gray)
        c.drawCentredString(width / 2, 50, f"Page {idx + 1} • {name}'s Story & Coloring Book")
        c.showPage()

    # --- BONUS PAGE: NAME TRACING & WORD SEARCH ---
    c.setStrokeColor(colors.black)
    c.setLineWidth(2)
    c.rect(35, 35, width - 70, height - 70, fill=0, stroke=1)

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 22)
    act_title = f"BONUS ACTIVITY: {name.upper()}'S WORKSHEET"
    c.drawCentredString(width / 2, height - 80, act_title)

    c.setFont("Helvetica-Bold", 14)
    c.drawString(65, height - 130, "1. Practice Writing Your Name:")
    c.setFont("Helvetica-Bold", 36)
    c.setFillColor(colors.HexColor("#cbd5e1"))
    for row in range(3):
        y_trace = height - 185 - (row * 55)
        c.drawString(75, y_trace, f"{name.upper()}    {name.upper()}")
        c.setStrokeColor(colors.HexColor("#94a3b8"))
        c.line(65, y_trace - 6, width - 65, y_trace - 6)

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(65, height - 380, f"2. Find Your Name ({name.upper()}) & Magic Words:")
    
    grid_size = 10
    grid = [[random.choice(string.ascii_uppercase) for _ in range(grid_size)] for _ in range(grid_size)]
    words = [name.upper()[:9], "BRAVE", "KIND", "MAGIC", "STAR"]
    for r_idx, w in enumerate(words):
        row_pos = r_idx * 2
        if row_pos < grid_size and len(w) <= grid_size:
            for c_idx, ch in enumerate(w):
                grid[row_pos][c_idx] = ch

    c.setFont("Courier-Bold", 18)
    start_x, start_y = 140, height - 430
    for r in range(grid_size):
        for col in range(grid_size):
            c.drawString(start_x + (col * 32), start_y - (r * 30), grid[r][col])

    c.setFont("Helvetica", 12)
    c.drawCentredString(width / 2, 70, f"Words to Find: {', '.join(words)}")
    c.showPage()

    c.save()
    buffer.seek(0)
    return buffer

if st.button("✨ Generate Printable Storybook & Coloring PDF", type="primary", use_container_width=True):
    if not api_key.strip():
        st.error("Palihug ibutang ang imong libre nga Google Gemini API Key sa ibabaw!")
    elif not child_name.strip():
        st.warning("Pagbutang og ngalan sa bata!")
    else:
        with st.spinner(f"Gisulat na ang estorya ug gi-drawing ang vector coloring book ni {child_name}..."):
            try:
                client = genai.Client(api_key=api_key.strip())
                book_data = generate_story_and_svgs(client, child_name.strip(), age, theme, moral, language)
                pdf_buf = build_pdf(child_name.strip(), age, theme, author_name.strip(), book_data, language)
                file_name = f"{child_name.strip().lower()}_coloring_storybook.pdf"

                st.success("Human na! (7 Pages Pure Black & White Vector Coloring Book PDF)")
                st.download_button(
                    label=f"⬇️ Download {file_name}",
                    data=pdf_buf,
                    file_name=file_name,
                    mime="application/pdf",
                    use_container_width=True
                )
            except Exception as e:
                st.error(f"Naay error: {e}")
