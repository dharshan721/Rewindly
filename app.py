import os
import tempfile
from pathlib import Path

import numpy as np
import streamlit as st
from PIL import Image, ImageOps, ImageDraw, ImageFont
from moviepy import ImageClip, VideoFileClip, concatenate_videoclips, CompositeVideoClip

st.set_page_config(page_title="Rewindly | Your Story", page_icon="✨", layout="wide")

st.markdown("""
<style>
.stApp {background:#0b1020;color:#f8fafc;}
[data-testid="stHeader"] {background:rgba(11,16,32,.9);}
.hero {padding:26px 8px 12px;}
.hero h1 {font-size:clamp(2.5rem,6vw,4.5rem);line-height:1;margin-bottom:8px;}
.hero p {color:#b8c2d9;font-size:1.08rem;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <div style="color:#a78bfa;font-weight:700;letter-spacing:3px;">REWINDLY · EVERY MOMENT, ONE BEAUTIFUL STORY</div>
  <h1>Your memories.<br><span style="color:#a78bfa;">Your story.</span></h1>
  <p>Turn your photos and videos into a personal year-in-review film.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("Your recap settings")
    year = st.selectbox("Recap year", [2026, 2025, 2024], index=0)
    theme = st.selectbox("Visual theme", ["Midnight", "Warm Memories", "Clean Minimal"])
    person_name = st.text_input("Name (optional)", "")
    title_text = st.text_input("Opening title", f"My {year}")
    subtitle = st.text_input("Opening message", "A year full of moments, memories and stories.")
    st.caption("Captions are editable. Rewindly does not identify people or understand photo contents yet.")

st.markdown("### 1. Upload your memories")
uploads = st.file_uploader(
    "Choose photos and short videos", type=["jpg", "jpeg", "png", "webp", "mp4", "mov", "m4v", "avi"],
    accept_multiple_files=True, help="For a smoother first run, use 5–20 photos and up to 3 short videos."
)

st.markdown("### 2. Shape your story")
duration_per_photo = st.slider("Seconds per photo", 2, 5, 3)
max_video_seconds = st.slider("Maximum recap length (seconds)", 15, 60, 30)
intro_seconds = st.slider("Opening title duration", 2, 5, 3)
ending_seconds = st.slider("New Year ending duration", 3, 7, 5)

CAPTIONS = [
    "The people who made it unforgettable.",
    "Little moments, big happiness.",
    "Places changed, memories stayed.",
    "A smile worth remembering.",
    "I laughed, I learned, I grew.",
    "Some moments became forever memories.",
    "Every small step mattered.",
    "A chapter I will always carry."
]


def safe_font(size):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf"
    ]
    for candidate in candidates:
        if os.path.exists(candidate):
            try:
                return ImageFont.truetype(candidate, size)
            except Exception:
                pass
    return ImageFont.load_default()


def palette(theme_name):
    if theme_name == "Warm Memories":
        return (44, 29, 27), (255, 205, 150), (255, 247, 235)
    if theme_name == "Clean Minimal":
        return (245, 243, 239), (55, 65, 81), (25, 30, 40)
    return (13, 18, 36), (220, 184, 115), (248, 250, 252)


def fit_cover(image, size):
    image = ImageOps.exif_transpose(image).convert("RGB")
    target_w, target_h = size
    scale = max(target_w / image.width, target_h / image.height)
    resized = image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
    left = (resized.width - target_w) // 2
    top = (resized.height - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def centered_text(draw, text, y, font, fill, width=1080):
    box = draw.textbbox((0, 0), text, font=font)
    x = (width - (box[2] - box[0])) // 2
    draw.text((x, y), text, font=font, fill=fill)


def make_title_card(path, title, subtitle_text, theme_name, is_ending=False, name=""):
    bg, accent, fg = palette(theme_name)
    canvas = Image.new("RGB", (720, 1280), bg)
    draw = ImageDraw.Draw(canvas)
    # Quiet decorative frame and accent line.
    draw.rounded_rectangle((34, 34, 686, 1246), radius=28, outline=accent, width=2)
    if is_ending:
        centered_text(draw, "A CHAPTER OF MEMORIES", 360, safe_font(22), accent, 720)
        centered_text(draw, "GOODBYE 2026", 430, safe_font(52), fg, 720)
        centered_text(draw, "Thank you for every smile, lesson and memory.", 520, safe_font(19), fg, 720)
        draw.line((120, 590, 600, 590), fill=accent, width=2)
        centered_text(draw, "HELLO 2027", 650, safe_font(58), accent, 720)
        centered_text(draw, "New beginnings. More happiness. More memories.", 735, safe_font(18), fg, 720)
        centered_text(draw, "ALL IS WELL", 900, safe_font(54), accent, 720)
        centered_text(draw, "A beautiful journey lies ahead.", 980, safe_font(19), fg, 720)
    else:
        centered_text(draw, "REWINDLY PRESENTS", 350, safe_font(22), accent, 720)
        centered_text(draw, title[:28], 455, safe_font(62), fg, 720)
        centered_text(draw, subtitle_text[:48], 560, safe_font(21), fg, 720)
        if name.strip():
            centered_text(draw, f"A STORY BY {name.strip().upper()[:24]}", 660, safe_font(18), accent, 720)
        centered_text(draw, "365 DAYS · COUNTLESS MEMORIES", 1050, safe_font(18), accent, 720)
    canvas.save(path, quality=92)


def make_poster(image_paths, output_path, title, subtitle_text, theme_name):
    bg, accent, fg = palette(theme_name)
    canvas = Image.new("RGB", (1080, 1350), bg)
    draw = ImageDraw.Draw(canvas)
    draw.text((65, 55), "A YEAR TO REMEMBER", font=safe_font(27), fill=accent)
    draw.text((65, 105), title[:30], font=safe_font(66), fill=fg)
    draw.text((68, 190), subtitle_text[:55], font=safe_font(27), fill=fg)
    margin, gap, top = 65, 18, 270
    cell_w, cell_h = (1080 - 2 * margin - gap) // 2, 430
    positions = [(margin, top), (margin + cell_w + gap, top),
                 (margin, top + cell_h + gap), (margin + cell_w + gap, top + cell_h + gap)]
    for idx, path in enumerate(image_paths[:4]):
        try:
            with Image.open(path) as im:
                canvas.paste(fit_cover(im, (cell_w, cell_h)), positions[idx])
        except Exception:
            pass
    draw.line((65, 1195, 1015, 1195), fill=accent, width=3)
    draw.text((65, 1220), "MADE WITH REWINDLY", font=safe_font(23), fill=accent)
    canvas.save(output_path, quality=93)


def caption_overlay(text):
    overlay = Image.new("RGBA", (720, 1280), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    # Dark translucent lower panel makes words readable on varied photos.
    draw.rounded_rectangle((35, 1030, 685, 1215), radius=22, fill=(5, 8, 18, 185))
    font = safe_font(27)
    words = text.strip().split()
    lines, line = [], ""
    for word in words:
        test = (line + " " + word).strip()
        if draw.textbbox((0, 0), test, font=font)[2] > 580 and line:
            lines.append(line)
            line = word
        else:
            line = test
    if line:
        lines.append(line)
    y = 1080 - (len(lines) * 38) // 2
    for item in lines[:3]:
        centered_text(draw, item, y, font, (255, 255, 255, 255), 720)
        y += 42
    return np.array(overlay)


def make_video(media_items, captions, output_path, seconds_per_photo, max_seconds, intro_path, ending_path, intro_duration, ending_duration):
    clips = []
    opened = []
    try:
        intro = ImageClip(np.array(Image.open(intro_path).convert("RGB"))).with_duration(intro_duration)
        clips.append(intro)
        remaining = max(1.0, float(max_seconds) - intro_duration - ending_duration)
        for index, (kind, path) in enumerate(media_items):
            if remaining <= 0:
                break
            caption = captions[index] if index < len(captions) else CAPTIONS[index % len(CAPTIONS)]
            if kind == "image":
                with Image.open(path) as im:
                    frame = fit_cover(im, (720, 1280))
                    draw = ImageDraw.Draw(frame, "RGBA")
                    draw.rounded_rectangle((35, 1030, 685, 1215), radius=22, fill=(5, 8, 18, 185))
                    font = safe_font(27)
                    centered_text(draw, caption[:48], 1090, font, (255, 255, 255, 255), 720)
                    frame_array = np.array(frame)
                duration = min(float(seconds_per_photo), remaining)
                clips.append(ImageClip(frame_array).with_duration(duration))
            else:
                video = VideoFileClip(path, audio=False)
                opened.append(video)
                if not video.duration or video.duration <= 0:
                    continue
                duration = min(float(video.duration), 4.0, remaining)
                video = video.subclipped(0, duration).resized(height=1280)
                video = video.cropped(x_center=video.w / 2, y_center=video.h / 2, width=720, height=1280)
                overlay = ImageClip(caption_overlay(caption)).with_duration(duration)
                clips.append(CompositeVideoClip([video, overlay], size=(720, 1280)).with_duration(duration))
            remaining -= duration
        ending = ImageClip(np.array(Image.open(ending_path).convert("RGB"))).with_duration(ending_duration)
        clips.append(ending)
        final = concatenate_videoclips(clips, method="compose")
        final.write_videofile(output_path, fps=20, codec="libx264", audio=False, preset="ultrafast", threads=2, logger=None)
        final.close()
    finally:
        for clip in clips:
            try:
                clip.close()
            except Exception:
                pass
        for video in opened:
            try:
                video.close()
            except Exception:
                pass


if uploads:
    st.success(f"{len(uploads)} file(s) selected.")
    st.caption("Add a personal caption for each memory. Leave a box empty to use a suggested emotional line.")
    caption_values = []
    for i, uploaded in enumerate(uploads):
        suggested = CAPTIONS[i % len(CAPTIONS)]
        caption_values.append(st.text_input(f"Caption for {uploaded.name}", value=suggested, key=f"caption_{i}"))

    if st.button("✨ Create my memory story", type="primary", use_container_width=True):
        with st.spinner("Creating your opening, memories and New Year ending..."):
            with tempfile.TemporaryDirectory(prefix="rewindly_") as temp_dir:
                media_items, image_paths = [], []
                for index, uploaded in enumerate(uploads):
                    suffix = Path(uploaded.name).suffix.lower()
                    saved = os.path.join(temp_dir, f"memory_{index:03d}{suffix}")
                    with open(saved, "wb") as f:
                        f.write(uploaded.getbuffer())
                    if suffix in [".jpg", ".jpeg", ".png", ".webp"]:
                        media_items.append(("image", saved))
                        image_paths.append(saved)
                    else:
                        media_items.append(("video", saved))
                if not media_items:
                    st.error("Please upload at least one supported photo or video.")
                else:
                    opening_path = os.path.join(temp_dir, "rewindly_opening.jpg")
                    ending_path = os.path.join(temp_dir, "rewindly_2027_ending.jpg")
                    collage_path = os.path.join(temp_dir, "rewindly_memory_poster.jpg")
                    video_path = os.path.join(temp_dir, "rewindly_story.mp4")
                    try:
                        make_title_card(opening_path, title_text, subtitle, theme, False, person_name)
                        make_title_card(ending_path, "", "", theme, True, person_name)
                        poster_images = image_paths[:4]
                        if not poster_images:
                            first_video = next(p for k, p in media_items if k == "video")
                            with VideoFileClip(first_video, audio=False) as v:
                                frame_path = os.path.join(temp_dir, "video_frame.jpg")
                                Image.fromarray(v.get_frame(0)).save(frame_path)
                            poster_images = [frame_path]
                        make_poster(poster_images, collage_path, title_text, subtitle, theme)
                        clean_captions = [c.strip() or CAPTIONS[i % len(CAPTIONS)] for i, c in enumerate(caption_values)]
                        make_video(media_items, clean_captions, video_path, duration_per_photo, max_video_seconds,
                                   opening_path, ending_path, intro_seconds, ending_seconds)
                        st.success("Your Rewindly memory story is ready!")
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown("#### Your memory collage")
                            st.image(collage_path, use_container_width=True)
                            with open(collage_path, "rb") as f:
                                st.download_button("Download memory poster", f.read(), file_name=f"rewindly_{year}_poster.jpg", mime="image/jpeg", use_container_width=True)
                            st.markdown("#### Opening poster")
                            st.image(opening_path, use_container_width=True)
                            with open(opening_path, "rb") as f:
                                st.download_button("Download opening poster", f.read(), file_name=f"rewindly_{year}_opening.jpg", mime="image/jpeg", use_container_width=True)
                        with col2:
                            st.markdown("#### Your recap video")
                            st.video(video_path)
                            with open(video_path, "rb") as f:
                                st.download_button("Download story video (MP4)", f.read(), file_name=f"rewindly_{year}_story.mp4", mime="video/mp4", use_container_width=True)
                            st.markdown("#### New Year ending poster")
                            st.image(ending_path, use_container_width=True)
                            with open(ending_path, "rb") as f:
                                st.download_button("Download 2027 ending poster", f.read(), file_name="rewindly_2027_ending.jpg", mime="image/jpeg", use_container_width=True)
                    except Exception as exc:
                        st.error("Generation failed. Try fewer or shorter videos and check that the files are supported.")
                        st.exception(exc)
else:
    st.info("Upload a few photos or videos to begin. Try 5 JPG photos first.")

st.markdown("---")
st.markdown("<div style='text-align:center;color:#8b97b3;'>REWINDLY · Every moment. One beautiful story.</div>", unsafe_allow_html=True)

