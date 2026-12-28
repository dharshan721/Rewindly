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

def draw_star(draw, cx, cy, radius, color):
    import math
    pts=[]
    for i in range(10):
        a=-math.pi/2+i*math.pi/5
        r=radius if i%2==0 else radius*0.42
        pts.append((cx+math.cos(a)*r,cy+math.sin(a)*r))
    draw.polygon(pts,fill=color)

def draw_heart(draw, cx, cy, size, color):
    r=size//2
    draw.ellipse((cx-r,cy-r,cx,cy),fill=color)
    draw.ellipse((cx,cy-r,cx+r,cy),fill=color)
    draw.polygon([(cx-r,cy-size//4),(cx+r,cy-size//4),(cx,cy+size)],fill=color)

def draw_glass(draw, cx, cy, color):
    draw.polygon([(cx-22,cy-28),(cx+22,cy-28),(cx+12,cy+5),(cx-12,cy+5)],outline=color)
    draw.line((cx,cy+5,cx,cy+38),fill=color,width=5)
    draw.line((cx-20,cy+40,cx+20,cy+40),fill=color,width=5)

def make_opening(path, year, name, photo_path=None):
    # Brand-created artwork only: uploaded photos are deliberately NOT used here.
    W, H = 720, 1280
    canvas = Image.new("RGB", (W, H), (8, 13, 28))
    px = canvas.load()
    for y in range(H):
        for x in range(W):
            glow = max(0, 1 - (((x-360)/520)**2 + ((y-420)/700)**2))
            px[x, y] = (int(8+12*glow), int(13+18*glow), int(28+32*glow))
    draw = ImageDraw.Draw(canvas)
    gold=(255,215,145); cream=(255,248,232); muted=(197,207,224)
    # Fireworks and confetti, all generated artwork.
    draw_burst(draw, 105, 245, 95, (255,190,90), 4)
    draw_burst(draw, 610, 330, 115, (105,175,255), 4)
    draw_burst(draw, 120, 1030, 78, (255,110,165), 4)
    draw_burst(draw, 610, 1010, 82, (110,225,190), 4)
    import random
    rng=random.Random(int(year))
    colors=[(255,205,110),(255,255,255),(125,185,255),(255,120,165),(120,225,190)]
    for _ in range(100):
        x,y=rng.randint(30,690),rng.randint(80,1190)
        c=rng.choice(colors)
        draw.rounded_rectangle((x,y,x+5,y+15),radius=2,fill=c)
    draw.rounded_rectangle((42,105,678,1175),radius=38,fill=(7,12,27),outline=(235,198,125),width=3)
    # Big, clear hierarchy. All text is comfortably readable on a phone.
    draw_star(draw, 210, 178, 20, (255,190,90)); draw_star(draw, 510, 178, 20, (120,190,255))
    text_center(draw, "REWINDLY PRESENTS", 165, safe_font(24,True), gold, W)
    text_center(draw, "YOUR YEAR", 300, safe_font(64,True), cream, W)
    text_center(draw, "IN", 385, safe_font(38,True), muted, W)
    text_center(draw, str(year), 445, safe_font(154,True), gold, W)
    draw.line((145,650,575,650),fill=(235,198,125),width=3)
    text_center(draw, "12 MONTHS. COUNTLESS MOMENTS.", 705, safe_font(27,True), cream, W)
    text_center(draw, "One life. A thousand little stories.", 765, safe_font(23), muted, W)
    if name.strip():
        text_center(draw, f"MADE FOR {name.strip().upper()[:20]}", 845, safe_font(25,True), gold, W)
    draw_star(draw, 125, 945, 20, (255,205,110)); draw_heart(draw, 595, 940, 28, (255,105,145))
    text_center(draw, "LAUGH  ·  LOVE  ·  GROW  ·  REMEMBER", 930, safe_font(20,True), cream, W)
    text_center(draw, "PRESS PLAY ON YOUR MEMORIES", 1060, safe_font(24,True), gold, W)
    text_center(draw, "Every moment. One beautiful story.", 1110, safe_font(19), muted, W)
    canvas.save(path, quality=96)


def make_ending(path, year, next_year=2027):
    W,H=720,1280
    canvas=Image.new("RGB",(W,H),(7,12,25))
    draw=ImageDraw.Draw(canvas)
    # Bright New Year celebration artwork, not a photo or advertisement.
    for cx,cy,rad,col in [(105,205,105,(255,190,75)),(610,230,110,(120,175,255)),(110,1030,85,(245,105,155)),(610,1010,95,(120,220,180))]:
        draw_burst(draw,cx,cy,rad,col,5)
    import random
    rng=random.Random(77)
    confetti=[(255,205,110),(255,255,255),(130,190,255),(255,125,160),(130,230,190)]
    for _ in range(150):
        x,y=rng.randint(25,695),rng.randint(45,1230)
        draw.rounded_rectangle((x,y,x+6,y+17),radius=2,fill=rng.choice(confetti))
    panel=Image.new("RGBA",(W,H),(0,0,0,0)); pd=ImageDraw.Draw(panel)
    pd.rounded_rectangle((42,100,678,1180),radius=42,fill=(5,10,23,242),outline=(245,205,125,255),width=4)
    canvas=Image.alpha_composite(canvas.convert("RGBA"),panel); draw=ImageDraw.Draw(canvas)
    draw_star(draw, 120, 175, 24, (255,190,80)); draw_star(draw, 600, 175, 24, (120,190,255))
    text_center(draw,"THE NEXT CHAPTER STARTS NOW",155,safe_font(23,True),(255,226,170,255),W)
    text_center(draw,"GOODBYE",265,safe_font(54,True),(255,248,235,255),W)
    text_center(draw,str(year),335,safe_font(145,True),(255,211,125,255),W)
    draw.line((130,520,590,520),fill=(235,198,125,255),width=4)
    draw_glass(draw, 205, 615, (255,205,110)); draw_glass(draw, 515, 615, (255,205,110))
    text_center(draw,"HELLO",580,safe_font(56,True),(255,248,235,255),W)
    text_center(draw,str(next_year),650,safe_font(150,True),(255,211,125,255),W)
    text_center(draw,"NEW DREAMS. NEW HOPE. NEW MEMORIES.",850,safe_font(24,True),(255,235,202,255),W)
    text_center(draw,"May this year bring you",920,safe_font(27),(245,241,232,255),W)
    text_center(draw,"more reasons to smile.",965,safe_font(30,True),(245,241,232,255),W)
    draw.line((150,1040,570,1040),fill=(235,198,125,255),width=3)
    draw_star(draw, 145, 1105, 22, (255,205,110)); draw_star(draw, 575, 1105, 22, (255,205,110))
    text_center(draw,"ALL IS WELL",1080,safe_font(52,True),(255,220,150,255),W)
    canvas.convert("RGB").save(path,quality=96)


def make_memory_poster(image_paths, path, year, name=""):
    # A second original graphic poster. Uploaded media is shown in the film only.
    W,H=1080,1350
    canvas=Image.new("RGB",(W,H),(9,15,31)); draw=ImageDraw.Draw(canvas)
    draw_burst(draw,115,270,135,(255,190,80),6)
    draw_burst(draw,960,360,150,(105,170,255),6)
    draw_burst(draw,130,1120,110,(245,105,155),5)
    draw_burst(draw,950,1110,120,(110,220,185),5)
    import random
    rng=random.Random(2026)
    palette=[(255,205,110),(255,255,255),(125,185,255),(255,120,165),(120,225,190)]
    for _ in range(180):
        x,y=rng.randint(20,1060),rng.randint(20,1330)
        draw.ellipse((x,y,x+7,y+7),fill=rng.choice(palette))
    draw.rounded_rectangle((55,65,1025,1285),radius=42,fill=(8,14,29),outline=(235,198,125),width=4)
    gold=(255,215,145); cream=(255,248,232); muted=(195,205,222)
    draw_star(draw, 185, 145, 24, (255,190,90)); draw_star(draw, 895, 145, 24, (120,190,255))
    text_center(draw,"REWINDLY  /  YEAR IN REVIEW",125,safe_font(30,True),gold,W)
    text_center(draw,str(year),220,safe_font(190,True),gold,W)
    text_center(draw,"A YEAR TO REMEMBER",470,safe_font(55,True),cream,W)
    draw.line((190,570,890,570),fill=(235,198,125),width=4)
    text_center(draw,"12 MONTHS  ·  COUNTLESS MOMENTS",635,safe_font(34,True),cream,W)
    text_center(draw,"Some made us laugh.",735,safe_font(32),muted,W)
    text_center(draw,"Some made us stronger.",790,safe_font(32),muted,W)
    text_center(draw,"All became part of our story.",845,safe_font(32,True),cream,W)
    if name.strip():
        text_center(draw,f"{name.strip().upper()[:24]}'S YEAR",940,safe_font(38,True),gold,W)
    draw_star(draw, 135, 1050, 22, (255,205,110)); draw_heart(draw, 945, 1045, 30, (255,105,145))
    text_center(draw,"GROWTH  ·  GRATITUDE  ·  GOOD MEMORIES",1035,safe_font(25,True),gold,W)
    text_center(draw,"EVERY MOMENT. ONE BEAUTIFUL STORY.",1150,safe_font(25,True),cream,W)
    canvas.save(path,quality=96)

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
    st.caption("Original New Year artwork for posters; your uploaded photos and videos appear in the memory film.")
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
                    poster_images = []  # Original Rewindly artwork; uploaded media stays in the recap film.
                    make_opening(opening, year, person_name)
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
                        st.markdown("### ✨ Your designed year-review poster")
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




