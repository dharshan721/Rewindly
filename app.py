import os
import tempfile
from pathlib import Path

import streamlit as st
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont
from moviepy import ImageClip, VideoFileClip, concatenate_videoclips

st.set_page_config(page_title="Rewindly | Your 2026 Story", page_icon="✨", layout="wide")

st.markdown("""
<style>
.stApp {background: #0b1020; color: #f8fafc;}
[data-testid="stHeader"] {background: rgba(11,16,32,0.9);}
.hero {padding: 28px 8px 12px 8px;}
.hero h1 {font-size: clamp(2.5rem, 6vw, 4.5rem); line-height:1.0; margin-bottom:8px;}
.hero p {color:#b8c2d9; font-size:1.1rem;}
.panel {background:#151d33; border:1px solid #283653; border-radius:18px; padding:20px;}
.small {color:#aab6d0; font-size:.9rem;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <div style="color:#a78bfa;font-weight:700;letter-spacing:3px;">REWINDLY · 2026 EDITION</div>
  <h1>Your 2026.<br><span style="color:#a78bfa;">Your Story.</span></h1>
  <p>Turn your photos and videos into a year recap worth sharing. No editing skills required.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("Your recap settings")
    year = st.selectbox("Recap year", [2026, 2025, 2024], index=0)
    theme = st.selectbox("Poster theme", ["Midnight", "Warm Memories", "Clean Minimal"])
    title_text = st.text_input("Recap title", f"My {year}")
    subtitle = st.text_input("Short message", "A year full of moments.")
    st.caption("Your files are processed in this app session. Avoid uploading private or sensitive media.")

st.markdown("### 1. Upload your memories")
uploads = st.file_uploader(
    "Choose photos and short videos",
    type=["jpg", "jpeg", "png", "webp", "mp4", "mov", "m4v", "avi"],
    accept_multiple_files=True,
    help="For the first version, try 5–20 photos and up to 3 short videos."
)

st.markdown("### 2. Choose your video length")
duration_per_photo = st.slider("Seconds per photo", min_value=2, max_value=5, value=3)
max_video_seconds = st.slider("Maximum recap length (seconds)", min_value=15, max_value=60, value=30)

def safe_font(size):
    candidates = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
    ]
    for candidate in candidates:
        if os.path.exists(candidate):
            try:
                return ImageFont.truetype(candidate, size)
            except Exception:
                pass
    return ImageFont.load_default()

def fit_cover(image, size):
    image = ImageOps.exif_transpose(image).convert("RGB")
    target_w, target_h = size
    scale = max(target_w / image.width, target_h / image.height)
    new_size = (int(image.width * scale), int(image.height * scale))
    image = image.resize(new_size, Image.Resampling.LANCZOS)
    left = (image.width - target_w) // 2
    top = (image.height - target_h) // 2
    return image.crop((left, top, left + target_w, top + target_h))

def make_poster(image_paths, output_path, title, subtitle, theme_name):
    if theme_name == "Warm Memories":
        bg = (44, 29, 27)
        accent = (255, 205, 150)
        text_color = (255, 247, 235)
    elif theme_name == "Clean Minimal":
        bg = (245, 243, 239)
        accent = (55, 65, 81)
        text_color = (25, 30, 40)
    else:
        bg = (13, 18, 36)
        accent = (167, 139, 250)
        text_color = (248, 250, 252)

    canvas = Image.new("RGB", (1080, 1350), bg)
    draw = ImageDraw.Draw(canvas)
    draw.text((70, 55), "A YEAR TO REMEMBER", font=safe_font(27), fill=accent)
    draw.text((70, 105), title[:36], font=safe_font(72), fill=text_color)
    draw.text((72, 200), subtitle[:65], font=safe_font(30), fill=text_color)

    # Build a clean 2-column photo collage.
    margin, gap = 65, 18
    top = 285
    cell_w = (1080 - 2 * margin - gap) // 2
    cell_h = 440
    positions = [
        (margin, top), (margin + cell_w + gap, top),
        (margin, top + cell_h + gap), (margin + cell_w + gap, top + cell_h + gap)
    ]
    chosen = image_paths[:4]
    for idx, path in enumerate(chosen):
        try:
            with Image.open(path) as im:
                tile = fit_cover(im, (cell_w, cell_h))
                canvas.paste(tile, positions[idx])
        except Exception:
            pass

    footer_y = 1230
    draw.line((70, footer_y - 20, 1010, footer_y - 20), fill=accent, width=3)
    draw.text((70, footer_y), "MADE WITH REWINDLY", font=safe_font(24), fill=accent)
    canvas.save(output_path, quality=94)

def make_video(media_items, output_path, seconds_per_photo, max_seconds):
    clips = []
    opened_video_clips = []
    try:
        for kind, path in media_items:
            if kind == "image":
                with Image.open(path) as im:
                    frame = fit_cover(im, (1080, 1920))
                    frame_array = np.array(frame)
                clip = ImageClip(frame_array).with_duration(seconds_per_photo)
                clips.append(clip)
            else:
                video = VideoFileClip(path, audio=False)
                opened_video_clips.append(video)
                if video.duration and video.duration > 0:
                    target_duration = min(float(video.duration), 4.0)
                    video = video.subclipped(0, target_duration)
                    # Fill a vertical 9:16 frame without stretching.
                    video = video.resized(height=1920)
                    video = video.cropped(
                        x_center=video.w / 2,
                        y_center=video.h / 2,
                        width=1080,
                        height=1920
                    )
                    clips.append(video)
        if not clips:
            raise ValueError("No usable media files were found.")

        # Keep the final video within the selected maximum duration.
        final_clips = []
        remaining = float(max_seconds)
        for clip in clips:
            if remaining <= 0:
                break
            take = min(float(clip.duration), remaining)
            final_clips.append(clip.subclipped(0, take))
            remaining -= take

        final = concatenate_videoclips(final_clips, method="compose")
        final.write_videofile(
            output_path,
            fps=24,
            codec="libx264",
            audio=False,
            preset="ultrafast",
            logger=None
        )
        final.close()
    finally:
        for clip in opened_video_clips:
            try:
                clip.close()
            except Exception:
                pass
        for clip in clips:
            try:
                clip.close()
            except Exception:
                pass

if uploads:
    st.success(f"{len(uploads)} file(s) selected.")
    st.caption("Files are ordered by the order selected. The first four usable photos appear on the poster.")
    if st.button("✨ Generate my 2026 recap", type="primary", use_container_width=True):
        with st.spinner("Preparing your memories and generating your recap..."):
            with tempfile.TemporaryDirectory(prefix="rewindly_") as temp_dir:
                media_items = []
                image_paths = []
                for index, uploaded in enumerate(uploads):
                    suffix = Path(uploaded.name).suffix.lower()
                    saved_path = os.path.join(temp_dir, f"memory_{index:03d}{suffix}")
                    with open(saved_path, "wb") as f:
                        f.write(uploaded.getbuffer())
                    if suffix in [".jpg", ".jpeg", ".png", ".webp"]:
                        media_items.append(("image", saved_path))
                        image_paths.append(saved_path)
                    else:
                        media_items.append(("video", saved_path))

                if not media_items:
                    st.error("Please upload at least one supported photo or video.")
                else:
                    poster_path = os.path.join(temp_dir, "rewindly_poster.jpg")
                    video_path = os.path.join(temp_dir, "rewindly_recap.mp4")
                    try:
                        if image_paths:
                            make_poster(image_paths, poster_path, title_text, subtitle, theme)
                        else:
                            # Extract a representative frame from the first uploaded video.
                            first_video = next((p for k, p in media_items if k == "video"), None)
                            with VideoFileClip(first_video) as v:
                                frame = Image.fromarray(v.get_frame(0))
                                frame.save(os.path.join(temp_dir, "video_frame.jpg"))
                            make_poster([os.path.join(temp_dir, "video_frame.jpg")], poster_path, title_text, subtitle, theme)

                        make_video(media_items, video_path, duration_per_photo, max_video_seconds)

                        st.success("Your recap is ready!")
                        left, right = st.columns(2)
                        with left:
                            st.markdown("#### Your poster")
                            st.image(poster_path, use_container_width=True)
                            with open(poster_path, "rb") as f:
                                st.download_button("Download poster (JPG)", f.read(), file_name=f"rewindly_{year}_poster.jpg", mime="image/jpeg", use_container_width=True)
                        with right:
                            st.markdown("#### Your recap video")
                            st.video(video_path)
                            with open(video_path, "rb") as f:
                                st.download_button("Download video (MP4)", f.read(), file_name=f"rewindly_{year}_recap.mp4", mime="video/mp4", use_container_width=True)
                    except Exception as exc:
                        st.error("Generation failed. Check that your videos are supported MP4/MOV files and try a smaller upload.")
                        st.exception(exc)
else:
    st.info("Upload a few photos or videos to begin. For your first test, use 5 JPG photos.")

st.markdown("---")
st.markdown("<div style='text-align:center;color:#8b97b3;'>REWINDLY · Every moment. One beautiful story.</div>", unsafe_allow_html=True)
