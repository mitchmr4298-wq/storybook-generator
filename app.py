import io
import json
import random
import string
import urllib.parse
import requests
import streamlit as st
from PIL import Image
from google import genai
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.utils import simpleSplit, ImageReader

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
include_art = st.checkbox("🎨 I-generate ang Black & White Coloring Art sa matag Chapter (100% Libre)", value=True)

def generate_story_chapters(key, name, child_age, story_theme, lesson, lang):
    client = genai.Client(api_key=key)
    lang_inst = "Write in simple, engaging English suitable for a children's bedtime storybook." if "English" in lang else "Isulat sa simple, magaan, at nakakaaliw na Tagalog na pambata."
    
    prompt = f"""
    Write a heartwarming 5-chapter children's storybook starring a {child_age}-year-old child named {name}.
    Theme: {story_theme}
    Moral Lesson: {lesson}
    {lang_inst}

    Return ONLY a valid JSON array of 5 objects. Each object must have exact keys:
    "title": short chapter title without 'Chapter 1:' prefix (max 35 characters)
    "story": 2 engaging paragraphs (around 90 to 120 words total)
    "art_prompt": simple visual description of the scene for a kids coloring book page (e.g. 'cute baby triceratops dinosaur in a jungle with big leaves')
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )
    data = json.loads(response.text.strip())
    return data[:5]

def fetch_coloring_image(scene_desc, seed_num):
    try:
        full_prompt = f"children coloring book page, {scene_desc}, clean bold black outlines on pure white background, cute cartoon line art, no shading, no grayscale, simple shapes for kids to color"
        encoded = urllib.parse.quote(full_prompt)
        domain = ["image", "pollinations", "ai"].join(".") if False else ".".join(["image", "pollinations", "ai"])
        url = f"https://{domain}/prompt/{encoded}?width=800&height=480&seed={seed_num}&nologo=true"
        resp = requests.get(url, timeout=25)
        if resp.status_code == 200:
            img = Image.open(io.BytesIO(resp.content)).convert("RGB")
            return ImageReader(img)
    except Exception:
        pass
    return None

def build_pdf(name, child_age, story_theme, author, chapters, lang, use_art):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # --- PAGE 1: COVER PAGE ---
    c.setFillColor(colors.HexColor("#1e3a8a"))
    c.rect(0, 0, width, height, fill=1, stroke=0)
    
    c.setStrokeColor(colors.HexColor("#facc15"))
    c.setLineWidth(6)
    c.rect(30, 30, width - 60, height - 60, fill=0, stroke=1)

    c.setFillColor(colors.HexColor("#facc15"))
    c.setFont("Helvetica-Bold", 26)
    title_top = "THE MAGICAL ADVENTURE OF" if "English" in lang else "ANG MAHIWAGANG KWENTO NI"
    c.drawCentredString(width / 2, height - 160, title_top)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 46)
    c.drawCentredString(width / 2, height - 225, name.upper())

    c.setFillColor(colors.HexColor("#93c5fd"))
    c.setFont("Helvetica-Oblique", 18)
    c.drawCentredString(width / 2, height - 275, f"A {story_theme} Story & Coloring Book")

    c.setFillColor(colors.HexColor("#fbbf24"))
    c.circle(width / 2, height / 2 - 10, 75, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#1e3a8a"))
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(width / 2, height / 2 - 5, "SPECIALLY MADE")
    c.drawCentredString(width / 2, height / 2 - 25, f"FOR AGE {child_age}")

    c.setFillColor(colors.white)
    c.setFont("Helvetica", 14)
    c.drawCentredString(width / 2, 80, f"Published by {author}")
    c.showPage()

    # --- STORY + COLORING CHAPTER PAGES ---
    for idx, chap in enumerate(chapters, start=1):
        chap_title = str(chap.get("title", f"Part {idx}")).strip()
        body_text = str(chap.get("story", "")).strip()
        art_desc = str(chap.get("art_prompt", f"{story_theme} cute cartoon scene")).strip()

        c.setFillColor(colors.HexColor("#fffbeb"))
        c.rect(0, 0, width, height, fill=1, stroke=0)
        c.setStrokeColor(colors.HexColor("#f59e0b"))
        c.setLineWidth(3)
        c.rect(35, 35, width - 70, height - 70, fill=0, stroke=1)

        c.setFillColor(colors.HexColor("#b45309"))
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(width / 2, height - 80, f"CHAPTER {idx}")

        c.setFillColor(colors.HexColor("#1e293b"))
        c.setFont("Helvetica-Bold", 22)
        c.drawCentredString(width / 2, height - 115, chap_title[:42])

        # Coloring Box (With Real AI Line Art!)
        box_x, box_y, box_w, box_h = 75, height - 375, width - 150, 230
        c.setFillColor(colors.white)
        c.setStrokeColor(colors.HexColor("#475569"))
        c.setLineWidth(2)
        c.rect(box_x, box_y, box_w, box_h, fill=1, stroke=1)

        img_reader = fetch_coloring_image(art_desc, idx * 101) if use_art else None
        if img_reader:
            c.drawImage(img_reader, box_x + 4, box_y + 4, width=box_w - 8, height=box_h - 8, preserveAspectRatio=True, anchor='c')
        else:
            c.setFillColor(colors.HexColor("#64748b"))
            c.setFont("Helvetica-Oblique", 11)
            c.drawCentredString(width / 2, box_y + (box_h / 2), f"[ Color & Draw: {chap_title} ]")

        # Story Paragraphs
        c.setFillColor(colors.HexColor("#0f172a"))
        c.setFont("Helvetica", 15)
        y_pos = height - 415
        for para in body_text.splitlines():
            para = para.strip()
            if not para:
                continue
            wrapped = simpleSplit(para, "Helvetica", 15, width - 150)
            for wline in wrapped:
                if y_pos < 75:
                    break
                c.drawString(75, y_pos, wline)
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
        with st.spinner(f"Gisulat na ang estorya ug gi-drawing ang coloring pages ni {child_name} (20-30s)..."):
            try:
                chapters = generate_story_chapters(api_key.strip(), child_name.strip(), age, theme, moral, language)
                pdf_buf = build_pdf(child_name.strip(), age, theme, author_name.strip(), chapters, language, include_art)
                file_name = f"{child_name.strip().lower()}_storybook_coloring.pdf"
                
                st.success(f"Human na! ({len(chapters) + 2} Pages A4 Story & Coloring Book PDF)")
                st.download_button(
                    label=f"⬇️ Download {file_name}",
                    data=pdf_buf,
                    file_name=file_name,
                    mime="application/pdf",
                    use_container_width=True
                )
            except Exception as e:
                st.error(f"Naay error: {e}")
                
