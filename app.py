import os
import tempfile
from pathlib import Path

import numpy as np
import streamlit as st
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter
from moviepy import ImageClip, VideoFileClip, CompositeVideoClip, concatenate_videoclips, vfx

st.set_page_config(page_title="Rewindly | Your year, beautifully remembered", page_icon="✨", layout="wide")

# ---------- Visual identity ----------
st.markdown("""
<style>
.stApp {background: radial-gradient(circle at 15% 0%, #25304a 0, #101522 38%, #090d16 100%); color:#f7f3ec;}
[data-testid="stHeader"] {background:rgba(9,13,22,.88);}
.block-container {max-width:1180px; padding-top:2rem;}
.hero {padding:34px 8px 22px;}
.eyebrow {color:#d7b979; letter-spacing:4px; font-size:.78rem; font-weight:800;}
.hero h1 {font-family:Georgia,serif; font-size:clamp(3rem,7vw,5.8rem); line-height:.98; color:#f7f0e5; margin:14px 0;}
.hero p {color:#b9c2d1; font-size:1.08rem; max-width:650px;}
.stButton button[kind="primary"] {background:linear-gradient(100deg,#caa45d,#f0d69d); color:#17130d; border:0; font-weight:800;}
div[data-testid="stFileUploader"] {background:rgba(255,255,255,.035); border:1px solid #343d50; border-radius:16px; padding:12px;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <div class="eyebrow">REWINDLY · YOUR YEAR, BEAUTIFULLY REMEMBERED</div>
  <h1>Not just photos.<br><span style="color:#d7b979;">A whole story.</span></h1>
  <p>A cinematic memory film made from the moments you choose. Your photos stay the focus — no random captions covering them.</p>
</div>
""", unsafe_allow_html=True)

# ---------- Helpers ----------
def safe_font(size, bold=False):
    candidates = []
    if bold:
        candidates += [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
            r"C:\\Windows\\Fonts\\arialbd.ttf",
        ]
    candidates += [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf",
        r"C:\\Windows\\Fonts\\georgia.ttf",
        r"C:\\Windows\\Fonts\\arial.ttf",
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
    tw, th = size
    scale = max(tw / image.width, th / image.height)
    image = image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
    x, y = (image.width - tw) // 2, (image.height - th) // 2
    return image.crop((x, y, x + tw, y + th))

def text_center(draw, text, y, font, fill, width):
    box = draw.textbbox((0, 0), text, font=font)
    draw.text(((width - (box[2] - box[0])) / 2, y), text, font=font, fill=fill)

def add_vertical_gradient(image, top_alpha=15, bottom_alpha=205):
    w, h = image.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = layer.load()
    for y in range(h):
        a = int(top_alpha + (bottom_alpha - top_alpha) * (y / max(1, h - 1)))
        for x in range(w):
            px[x, y] = (5, 8, 15, a)
    return Image.alpha_composite(image.convert("RGBA"), layer)

def make_opening(path, year, name, photo_path=None):
    size = (720, 1280)
    if photo_path:
        with Image.open(photo_path) as im:
            bg = fit_cover(im, size).filter(ImageFilter.GaussianBlur(1.2)).convert("RGBA")
    else:
        bg = Image.new("RGBA", size, (13, 18, 31, 255))
    bg = add_vertical_gradient(bg, 35, 225)
    draw = ImageDraw.Draw(bg)
    # Fine frame and editorial layout
    draw.rounded_rectangle((28, 28, 692, 1252), radius=24, outline=(220,190,130,180), width=2)
    draw.text((58, 88), "REWINDLY ORIGINAL", font=safe_font(17, True), fill=(230,202,150,255))
    draw.line((58, 130, 662, 130), fill=(220,190,130,170), width=2)
    text_center(draw, str(year), 400, safe_font(112, True), (250,244,232,255), 720)
    text_center(draw, "THE YEAR I LIVED", 545, safe_font(34, True), (232,202,145,255), 720)
    text_center(draw, "A collection of moments that became memories.", 620, safe_font(18), (247,242,232,255), 720)
    if name.strip():
        text_center(draw, f"MADE FOR {name.strip().upper()[:24]}", 700, safe_font(17, True), (230,202,150,255), 720)
    text_center(draw, "PLAY · REMEMBER · REWIND", 1150, safe_font(16, True), (230,202,150,255), 720)
    bg.convert("RGB").save(path, quality=93)

def make_ending(path, year, next_year=2027):
    canvas = Image.new("RGB", (720, 1280), (10, 14, 24))
    draw = ImageDraw.Draw(canvas)
    # Warm halo and minimal gold frame
    for radius, alpha in [(260, 12), (190, 15), (120, 18)]:
        draw.ellipse((360-radius, 340-radius, 360+radius, 340+radius), fill=(int(115*alpha/18), int(88*alpha/18), int(42*alpha/18)))
    draw.rounded_rectangle((28, 28, 692, 1252), radius=24, outline=(215,180,112), width=2)
    text_center(draw, "THE NEXT CHAPTER", 250, safe_font(19, True), (218,187,126), 720)
    text_center(draw, "GOODBYE", 335, safe_font(34, True), (242,237,226), 720)
    text_center(draw, str(year), 390, safe_font(82, True), (242,237,226), 720)
    draw.line((145, 510, 575, 510), fill=(215,180,112), width=2)
    text_center(draw, "HELLO", 585, safe_font(32, True), (218,187,126), 720)
    text_center(draw, str(next_year), 635, safe_font(92, True), (247,220,165), 720)
    text_center(draw, "May the days ahead bring", 790, safe_font(21), (236,231,220), 720)
    text_center(draw, "peace, purpose and beautiful surprises.", 825, safe_font(21), (236,231,220), 720)
    draw.line((190, 925, 530, 925), fill=(215,180,112), width=2)
    text_center(draw, "ALL IS WELL", 985, safe_font(48, True), (247,220,165), 720)
    text_center(draw, "A new year. A fresh beginning.", 1060, safe_font(18), (195,199,207), 720)
    canvas.save(path, quality=94)

def make_memory_poster(image_paths, path, year, name=""):
    W, H = 1080, 1350
    canvas = Image.new("RGB", (W, H), (13, 18, 29))
    draw = ImageDraw.Draw(canvas)
    draw.text((64, 52), "REWINDLY / YEAR IN REVIEW", font=safe_font(22, True), fill=(218,187,126))
    draw.text((60, 92), str(year), font=safe_font(100, True), fill=(248,244,235))
    draw.text((68, 205), "THE MOMENTS THAT MADE IT MINE", font=safe_font(22, True), fill=(214,190,145))
    # Editorial asymmetric photo grid
    boxes = [(60,285,600,670),(620,285,1020,535),(620,555,1020,825),(60,690,600,1075)]
    for i, box in enumerate(boxes):
        if i < len(image_paths):
            x1,y1,x2,y2 = box
            try:
                with Image.open(image_paths[i]) as im:
                    canvas.paste(fit_cover(im, (x2-x1,y2-y1)), (x1,y1))
            except Exception:
                pass
    draw.line((62, 1140, 1018, 1140), fill=(218,187,126), width=2)
    draw.text((64, 1170), "A YEAR OF GROWTH, GRACE & GOOD MEMORIES.", font=safe_font(24, True), fill=(246,240,227))
    if name.strip():
        draw.text((64, 1220), f"THIS WAS {name.strip().upper()[:28]}'S YEAR.", font=safe_font(18), fill=(218,187,126))
    draw.text((64, 1290), "EVERY MOMENT. ONE BEAUTIFUL STORY.", font=safe_font(16, True), fill=(160,169,185))
    canvas.save(path, quality=94)

def image_motion_clip(frame, duration, size=(720,1280)):
    # Gentle Ken Burns zoom, clipped to a fixed portrait canvas.
    base = ImageClip(np.array(frame)).with_duration(duration)
    zoomed = base.resized(lambda t: 1.0 + 0.045 * (t / max(duration, 0.01)))
    comp = CompositeVideoClip([zoomed.with_position("center")], size=size).with_duration(duration)
    return comp.with_effects([vfx.FadeIn(min(0.35, duration / 3))])

def make_video(media, output, seconds_per_photo, max_seconds, opening, ending, intro_s, ending_s, include_audio=False):
    clips, opened = [], []
    try:
        intro = ImageClip(np.array(Image.open(opening).convert("RGB"))).with_duration(intro_s)
        clips.append(intro.with_effects([vfx.FadeIn(0.35)]))
        available = max(4.0, max_seconds - intro_s - ending_s)
        # Keep video clips modest to reduce Streamlit Cloud CPU usage.
        each_video_max = 3.5
        for kind, path in media:
            if available <= 0:
                break
            if kind == "image":
                with Image.open(path) as im:
                    frame = fit_cover(im, (720,1280))
                dur = min(float(seconds_per_photo), available)
                clips.append(image_motion_clip(frame, dur))
            else:
                source = VideoFileClip(path, audio=False)
                opened.append(source)
                if not source.duration or source.duration <= 0:
                    continue
                dur = min(float(source.duration), each_video_max, available)
                part = source.subclipped(0, dur)
                # Center-crop to 9:16 without stretching.
                part = part.resized(height=1280)
                if part.w < 720:
                    part = part.resized(width=720)
                part = part.cropped(x_center=part.w/2, y_center=part.h/2, width=720, height=1280)
                clips.append(part.with_effects([vfx.FadeIn(min(0.3, dur/3))]))
            available -= dur
        if not clips:
            raise ValueError("No usable photos or videos were found.")
        end_clip = ImageClip(np.array(Image.open(ending).convert("RGB"))).with_duration(ending_s)
        clips.append(end_clip.with_effects([vfx.FadeIn(0.4)]))
        final = concatenate_videoclips(clips, method="compose")
        final.write_videofile(output, fps=20, codec="libx264", audio=False, preset="ultrafast", threads=2, logger=None)
        final.close()
    finally:
        for clip in clips:
            try: clip.close()
            except Exception: pass
        for source in opened:
            try: source.close()
            except Exception: pass

# ---------- App ----------
with st.sidebar:
    st.header("Your film settings")
    year = st.selectbox("Recap year", [2026, 2025, 2024], index=0)
    person_name = st.text_input("Name on the opening poster (optional)", "")
    st.markdown("**Visual style**")
    st.caption("Rewindly keeps the photos clean and uses words only on the opening and ending screens.")
    seconds_per_photo = st.slider("Seconds per photo", 2, 5, 3)
    max_seconds = st.slider("Maximum video length", 15, 60, 30)
    intro_seconds = st.slider("Opening screen", 3, 6, 4)
    ending_seconds = st.slider("Ending screen", 4, 8, 6)

st.markdown("### Add the moments you want to remember")
uploads = st.file_uploader(
    "Upload photos and short videos",
    type=["jpg", "jpeg", "png", "webp", "mp4", "mov", "m4v", "avi"],
    accept_multiple_files=True,
    help="For the best first result, upload 8–20 personal photos and 1–2 short videos."
)
st.info("Tip: Choose personal photos you would actually share. Rewindly does not yet identify the people or events in an image, so it will not invent captions about them.")

if uploads and st.button("✨ Create my cinematic recap", type="primary", use_container_width=True):
    if len(uploads) > 25:
        st.warning("For stable processing on Streamlit Cloud, please use 25 files or fewer.")
    else:
        with st.spinner("Building your opening, memory film and 2027 finale..."):
            with tempfile.TemporaryDirectory(prefix="rewindly_") as folder:
                media, image_paths = [], []
                for i, item in enumerate(uploads):
                    ext = Path(item.name).suffix.lower()
                    saved = os.path.join(folder, f"memory_{i:03d}{ext}")
                    with open(saved, "wb") as f:
                        f.write(item.getbuffer())
                    if ext in [".jpg", ".jpeg", ".png", ".webp"]:
                        media.append(("image", saved))
                        image_paths.append(saved)
                    else:
                        media.append(("video", saved))
                opening = os.path.join(folder, "rewindly_opening.jpg")
                ending = os.path.join(folder, "rewindly_2027_ending.jpg")
                poster = os.path.join(folder, "rewindly_memory_poster.jpg")
                video = os.path.join(folder, "rewindly_cinematic_recap.mp4")
                try:
                    poster_images = image_paths[:4]
                    if not poster_images:
                        first_video = next(p for k,p in media if k == "video")
                        with VideoFileClip(first_video, audio=False) as v:
                            still = os.path.join(folder, "first_frame.jpg")
                            Image.fromarray(v.get_frame(0)).save(still)
                        poster_images = [still]
                    make_opening(opening, year, person_name, poster_images[0] if poster_images else None)
                    make_ending(ending, year, 2027 if year == 2026 else year + 1)
                    make_memory_poster(poster_images, poster, year, person_name)
                    make_video(media, video, seconds_per_photo, max_seconds, opening, ending, intro_seconds, ending_seconds)
                    st.success("Your cinematic recap is ready.")
                    left, right = st.columns(2)
                    with left:
                        st.markdown("#### Opening poster")
                        st.image(opening, use_container_width=True)
                        with open(opening, "rb") as f:
                            st.download_button("Download opening poster", f.read(), f"rewindly_{year}_opening.jpg", "image/jpeg", use_container_width=True)
                        st.markdown("#### Memory poster")
                        st.image(poster, use_container_width=True)
                        with open(poster, "rb") as f:
                            st.download_button("Download memory poster", f.read(), f"rewindly_{year}_memories.jpg", "image/jpeg", use_container_width=True)
                    with right:
                        st.markdown("#### Preview your video")
                        st.video(video)
                        with open(video, "rb") as f:
                            st.download_button("Download cinematic recap (MP4)", f.read(), f"rewindly_{year}_cinematic_recap.mp4", "video/mp4", use_container_width=True)
                        st.markdown("#### New Year ending poster")
                        st.image(ending, use_container_width=True)
                        with open(ending, "rb") as f:
                            st.download_button("Download 2027 ending poster", f.read(), "rewindly_2027_ending.jpg", "image/jpeg", use_container_width=True)
                except Exception as exc:
                    st.error("The recap could not be generated. Try fewer or shorter videos.")
                    st.exception(exc)
elif not uploads:
    st.caption("Your photos will remain the main focus. Upload a few memories to create your film.")

st.markdown("---")
st.markdown("<div style='text-align:center;color:#a8afbd;padding:12px;'>REWINDLY · EVERY MOMENT. ONE BEAUTIFUL STORY.</div>", unsafe_allow_html=True)


