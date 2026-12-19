import io
import json
import time
import random
import string
import streamlit as st
from PIL import Image, ImageOps
from google import genai
from google.genai import types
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

def generate_story_chapters(client, name, child_age, story_theme, lesson, lang):
    lang_inst = "Write in simple, engaging English suitable for a children's bedtime storybook." if "English" in lang else "Isulat sa simple, magaan, at nakakaaliw na Tagalog na pambata."
    
    prompt = f"""
    Write a heartwarming 5-chapter children's storybook starring a {child_age}-year-old child named {name}.
    Theme: {story_theme}
    Moral Lesson: {lesson}
    {lang_inst}

    Return ONLY a valid JSON array of 5 objects. Each object must have exact keys:
    "title": short chapter title without 'Chapter 1:' prefix (max 35 characters)
    "story": 2 engaging paragraphs (around 90 to 120 words total)
    "art_prompt": simple visual description of cute cartoon characters for a kids coloring book page (e.g. 'cute baby triceratops dinosaur smiling next to a young explorer boy')
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )
    data = json.loads(response.text.strip())
    return data[:5]

def make_pure_bw_coloring_art(pil_img):
    gray = ImageOps.grayscale(pil_img)
    gray = ImageOps.autocontrast(gray, cutoff=2)
    bw = gray.point(lambda x: 0 if x < 180 else 255, '1')
    return bw.convert("RGB")

def generate_gemini_coloring_image(client, scene_desc, aspect="16:9"):
    full_prompt = (
        f"Children's coloring book page illustration: {scene_desc}. "
        "Thick clean black ink outlines on a 100% pure white background. "
        "Cute simple cartoon line art for kids to color, no shading, no gray areas, no solid black fills, no text."
    )
    # Suwayan ang Imagen 3 o Gemini Flash Image gamit ang imong API key
    for model_name in ["imagen-3.0-generate-002", "gemini-2.5-flash-image"]:
        try:
            if "imagen" in model_name:
                res = client.models.generate_images(
                    model=model_name,
                    prompt=full_prompt,
                    config=types.GenerateImagesConfig(
                        number_of_images=1,
                        aspect_ratio=aspect,
                        output_mime_type="image/png"
                    )
                )
                if res.generated_images:
                    img_bytes = res.generated_images[0].image.image_bytes
                    raw_img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
                    return ImageReader(make_pure_bw_coloring_art(raw_img))
            else:
                res = client.models.generate_content(
                    model=model_name,
                    contents=full_prompt,
                    config=types.GenerateContentConfig(response_modalities=["IMAGE"])
                )
                for part in res.candidates[0].content.parts:
                    if part.inline_data:
                        raw_img = Image.open(io.BytesIO(part.inline_data.data)).convert("RGB")
                        return ImageReader(make_pure_bw_coloring_art(raw_img))
        except Exception:
            continue
    return None

def build_pdf(client, name, child_age, story_theme, author, chapters, lang, progress_bar):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # --- PAGE 1: ILLUSTRATED COLORING BOOK COVER ---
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

    # Cover Coloring Art Box
    progress_bar.progress(0.15, text="Gi-drawing ang Cover Page illustration...")
    cover_art = generate_gemini_coloring_image(client, f"a happy {child_age}-year-old child surrounded by cute {story_theme} characters, book cover composition", aspect="1:1")
    cov_x, cov_y, cov_w, cov_h = 70, height - 630, width - 140, 400
    c.setStrokeColor(colors.black)
    c.setLineWidth(2)
    c.rect(cov_x, cov_y, cov_w, cov_h, fill=0, stroke=1)
    if cover_art:
        c.drawImage(cover_art, cov_x + 5, cov_y + 5, width=cov_w - 10, height=cov_h - 10, preserveAspectRatio=True, anchor='c')

    c.setFillColor(colors.HexColor("#1e3a8a"))
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(width / 2, 115, f"SPECIALLY CREATED FOR AGE {child_age}")
    c.setFillColor(colors.HexColor("#64748b"))
    c.setFont("Helvetica", 13)
    c.drawCentredString(width / 2, 75, f"Published by {author}")
    c.showPage()

    # --- STORY + COLORING CHAPTER PAGES ---
    for idx, chap in enumerate(chapters, start=1):
        progress_bar.progress(0.15 + (idx * 0.15), text=f"Gi-drawing ang Chapter {idx} coloring picture...")
        time.sleep(1.5)

        chap_title = str(chap.get("title", f"Part {idx}")).strip()
        body_text = str(chap.get("story", "")).strip()
        art_desc = str(chap.get("art_prompt", f"{story_theme} cute cartoon scene")).strip()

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

        # Pure Black & White Coloring Box
        box_x, box_y, box_w, box_h = 70, height - 385, width - 140, 250
        c.setFillColor(colors.white)
        c.setStrokeColor(colors.black)
        c.setLineWidth(2)
        c.rect(box_x, box_y, box_w, box_h, fill=1, stroke=1)

        img_reader = generate_gemini_coloring_image(client, art_desc, aspect="16:9")
        if img_reader:
            c.drawImage(img_reader, box_x + 4, box_y + 4, width=box_w - 8, height=box_h - 8, preserveAspectRatio=True, anchor='c')
        else:
            c.setFillColor(colors.HexColor("#64748b"))
            c.setFont("Helvetica-Oblique", 11)
            c.drawCentredString(width / 2, box_y + (box_h / 2), f"[ Color & Draw: {chap_title} ]")

        # Story Paragraphs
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
    progress_bar.progress(0.95, text="Gi-finalize ang Bonus Activity Worksheet...")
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
    progress_bar.progress(1.0, text="Human na!")
    return buffer

if st.button("✨ Generate Printable Storybook & Coloring PDF", type="primary", use_container_width=True):
    if not api_key.strip():
        st.error("Palihug ibutang ang imong libre nga Google Gemini API Key sa ibabaw!")
    elif not child_name.strip():
        st.warning("Pagbutang og ngalan sa bata!")
    else:
        pbar = st.progress(0.05, text="Gisulat na ang estorya ni Gemini...")
        try:
            client = genai.Client(api_key=api_key.strip())
            chapters = generate_story_chapters(client, child_name.strip(), age, theme, moral, language)
            pdf_buf = build_pdf(client, child_name.strip(), age, theme, author_name.strip(), chapters, language, pbar)
            file_name = f"{child_name.strip().lower()}_coloring_storybook.pdf"

            st.success(f"Human na! ({len(chapters) + 2} Pages Pure Black & White Coloring Book PDF)")
            st.download_button(
                label=f"⬇️ Download {file_name}",
                data=pdf_buf,
                file_name=file_name,
                mime="application/pdf",
                use_container_width=True
            )
        except Exception as e:
            st.error(f"Naay error: {e}")
