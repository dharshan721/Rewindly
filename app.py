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

def draw_burst(draw, cx, cy, radius, color, width=5):
    import math
    for angle in range(0, 360, 24):
        a = math.radians(angle)
        x1 = cx + math.cos(a) * radius * 0.30
        y1 = cy + math.sin(a) * radius * 0.30
        x2 = cx + math.cos(a) * radius
        y2 = cy + math.sin(a) * radius
        draw.line((x1, y1, x2, y2), fill=color, width=width)
        r = max(3, width)
        draw.ellipse((x2-r, y2-r, x2+r, y2+r), fill=color)

def add_emoji(draw, xy, glyph, size=76):
    emoji_path = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
    try:
        font = ImageFont.truetype(emoji_path, size)
        draw.text(xy, glyph, font=font, embedded_color=True)
    except Exception:
        draw.text(xy, "✦", font=safe_font(size, True), fill=(255, 220, 145))

def make_opening(path, year, name, photo_path=None):
    W, H = 720, 1280
    if photo_path:
        with Image.open(photo_path) as im:
            bg = fit_cover(im, (W,H)).filter(ImageFilter.GaussianBlur(2)).convert("RGBA")
    else:
        bg = Image.new("RGBA", (W,H), (10,15,28,255))
    shade = Image.new("RGBA", (W,H), (4,8,18,150))
    bg = Image.alpha_composite(bg, shade)
    draw = ImageDraw.Draw(bg)
    # strong frame, corner lights and a readable editorial title
    draw.rounded_rectangle((22,22,698,1258), radius=28, outline=(238,201,128,235), width=3)
    draw_burst(draw, 100, 260, 62, (255,211,130,230), 3)
    draw_burst(draw, 620, 260, 62, (255,211,130,230), 3)
    add_emoji(draw, (295, 300), "✨", 90)
    text_center(draw, "YOUR YEAR IN", 465, safe_font(30, True), (255,244,220,255), W)
    text_center(draw, str(year), 520, safe_font(142, True), (255,218,145,255), W)
    text_center(draw, "MY YEAR. MY STORY.", 700, safe_font(37, True), (255,255,255,255), W)
    text_center(draw, "A thousand little moments.", 770, safe_font(24), (255,239,210,255), W)
    if name.strip():
        text_center(draw, f"MADE FOR {name.strip().upper()[:22]}", 850, safe_font(21, True), (255,218,145,255), W)
    text_center(draw, "▶  PRESS PLAY ON THE MEMORIES", 1120, safe_font(18, True), (255,232,190,255), W)
    bg.convert("RGB").save(path, quality=95)

def make_ending(path, year, next_year=2027):
    W, H = 720, 1280
    canvas = Image.new("RGB", (W,H), (7,12,25))
    draw = ImageDraw.Draw(canvas)
    # celebration glow, fireworks and confetti create an actual New Year scene
    for cx,cy,rad,col in [
        (115,250,90,(255,190,75)), (600,300,105,(120,175,255)),
        (115,850,70,(245,105,155)), (610,900,85,(120,220,180))
    ]:
        draw_burst(draw,cx,cy,rad,col,4)
    import random
    rng = random.Random(27)
    confetti = [(255,205,110),(255,255,255),(130,190,255),(255,125,160),(130,230,190)]
    for _ in range(130):
        x, y = rng.randint(35,685), rng.randint(80,1190)
        c = rng.choice(confetti)
        draw.rounded_rectangle((x,y,x+5,y+15), radius=2, fill=c)
    # dark central panel keeps every word legible over the celebration
    panel = Image.new("RGBA",(W,H),(0,0,0,0))
    pd = ImageDraw.Draw(panel)
    pd.rounded_rectangle((55,160,665,1120), radius=42, fill=(5,10,22,225), outline=(231,195,120,255), width=3)
    canvas = Image.alpha_composite(canvas.convert("RGBA"),panel)
    draw = ImageDraw.Draw(canvas)
    add_emoji(draw,(300,195),"🎆",88)
    text_center(draw, "GOODBYE", 330, safe_font(36,True), (245,241,232,255), W)
    text_center(draw, str(year), 385, safe_font(105,True), (255,215,140,255), W)
    draw.line((150,520,570,520), fill=(224,185,110,255), width=3)
    add_emoji(draw,(300,555),"🥂",80)
    text_center(draw, "HELLO", 665, safe_font(40,True), (245,241,232,255), W)
    text_center(draw, str(next_year), 715, safe_font(128,True), (255,215,140,255), W)
    text_center(draw, "✨ NEW BEGINNINGS · NEW MEMORIES ✨", 865, safe_font(19,True), (255,242,211,255), W)
    text_center(draw, "May your days be filled with", 920, safe_font(22), (245,241,232,255), W)
    text_center(draw, "peace, love, laughter and endless hope.", 960, safe_font(20), (245,241,232,255), W)
    draw.line((165,1030,555,1030), fill=(224,185,110,255), width=2)
    text_center(draw, "ALL IS WELL", 1050, safe_font(51,True), (255,220,150,255), W)
    canvas.convert("RGB").save(path, quality=96)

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
    intro_seconds = st.slider("Opening screen", 4, 8, 6)
    ending_seconds = st.slider("Ending screen", 6, 10, 8)

st.markdown("### ✨ Add the moments you want to remember")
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
                    st.success("Your cinematic recap is ready. The opening and New Year finale are included in the MP4.")
                    left, right = st.columns(2)
                    with left:
                        st.markdown("### 🎬 Opening poster — shown first")
                        st.image(opening, use_container_width=True, output_format="PNG")
                        with open(opening, "rb") as f:
                            st.download_button("Download opening poster", f.read(), f"rewindly_{year}_opening.jpg", "image/jpeg", use_container_width=True)
                        st.markdown("### 📸 Your memory poster")
                        st.image(poster, use_container_width=True)
                        with open(poster, "rb") as f:
                            st.download_button("Download memory poster", f.read(), f"rewindly_{year}_memories.jpg", "image/jpeg", use_container_width=True)
                    with right:
                        st.markdown("### 🎞️ Your cinematic recap")
                        st.video(video)
                        with open(video, "rb") as f:
                            st.download_button("Download cinematic recap (MP4)", f.read(), f"rewindly_{year}_cinematic_recap.mp4", "video/mp4", use_container_width=True)
                        st.markdown("### 🎆 New Year finale — shown last")
                        st.image(ending, use_container_width=True, output_format="PNG")
                        with open(ending, "rb") as f:
                            st.download_button("Download 2027 ending poster", f.read(), "rewindly_2027_ending.jpg", "image/jpeg", use_container_width=True)
                except Exception as exc:
                    st.error("The recap could not be generated. Try fewer or shorter videos.")
                    st.exception(exc)
elif not uploads:
    st.caption("Your photos will remain the main focus. Upload a few memories to create your film.")

st.markdown("---")
st.markdown("<div style='text-align:center;color:#a8afbd;padding:12px;'>REWINDLY · EVERY MOMENT. ONE BEAUTIFUL STORY.</div>", unsafe_allow_html=True)



