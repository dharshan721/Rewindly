import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
from moviepy import ImageClip, VideoFileClip, concatenate_videoclips, AudioFileClip
import tempfile, os, math, random

st.set_page_config(page_title="Rewindly | Your Year, Your Story", page_icon="✨", layout="wide")

# ---------- Visual design ----------
W, H = 1080, 1920
BG = (10, 13, 34)
GOLD = (255, 205, 105)
WHITE = (255, 255, 255)


def font(size, bold=True):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in paths:
        try:
            return ImageFont.truetype(path, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


def fit_font(draw, text, max_width, start, min_size=30):
    for size in range(start, min_size - 1, -2):
        f = font(size)
        box = draw.textbbox((0, 0), text, font=f, stroke_width=1)
        if box[2] - box[0] <= max_width:
            return f
    return font(min_size)


def centered(draw, y, text, f, fill=WHITE, stroke=0, stroke_fill=(0,0,0)):
    box = draw.textbbox((0,0), text, font=f, stroke_width=stroke)
    x = (W - (box[2]-box[0])) // 2
    draw.text((x, y), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)


def fireworks(draw, seed=7):
    random.seed(seed)
    for cx, cy, radius, color in [(160,300,115,(255,190,85)),(900,420,135,(255,105,155)),(820,1190,105,(90,210,255)),(210,1500,90,(180,130,255))]:
        for i in range(18):
            a=2*math.pi*i/18
            x2=cx+math.cos(a)*radius
            y2=cy+math.sin(a)*radius
            draw.line((cx,cy,x2,y2), fill=color, width=7)
            rr=random.randint(7,13)
            draw.ellipse((x2-rr,y2-rr,x2+rr,y2+rr), fill=color)
    for _ in range(130):
        x=random.randint(25,W-25); y=random.randint(30,H-30); r=random.randint(3,8)
        c=random.choice([GOLD,(255,120,160),(110,205,255),(210,170,255)])
        draw.ellipse((x-r,y-r,x+r,y+r), fill=c)


def make_cover(year, title, subtitle):
    im=Image.new("RGB", (W,H), BG)
    d=ImageDraw.Draw(im)
    # subtle radial-like glow
    for r in range(520, 0, -20):
        col=(max(10,20-r//65), max(13,22-r//70), max(34,75-r//18))
        d.ellipse((W//2-r, H//2-r, W//2+r, H//2+r), fill=col)
    fireworks(d, 12)
    centered(d, 310, "✨  YOUR YEAR IN  ✨", font(66), GOLD)
    centered(d, 490, str(year), fit_font(d,str(year),980,310), WHITE, 3, (80,50,110))
    centered(d, 900, title.upper()[:24], fit_font(d,title.upper()[:24],960,88), WHITE)
    centered(d, 1040, subtitle[:42], fit_font(d,subtitle[:42],940,48), (225,230,255), 1, (10,10,30))
    # visual ribbon
    d.rounded_rectangle((145,1240,935,1395), radius=65, fill=(255,190,80), outline=(255,235,180), width=5)
    centered(d, 1273, "A YEAR WORTH REMEMBERING", font(39), (25,22,48))
    centered(d, 1580, "PRESS PLAY  •  RELIVE IT  •  SMILE", font(35), WHITE)
    centered(d, 1760, "REWINDLY  ✦  EVERY MOMENT. ONE BEAUTIFUL STORY.", font(25), (205,210,235))
    return im


def make_ending(year, closing):
    im=Image.new("RGB", (W,H), (8,10,28)); d=ImageDraw.Draw(im)
    fireworks(d, 31)
    # opaque central plate for readability
    d.rounded_rectangle((65,470,1015,1450), radius=65, fill=(15,18,48), outline=GOLD, width=7)
    centered(d, 570, "🎆  THE NEXT CHAPTER STARTS NOW  🎆", fit_font(d,"THE NEXT CHAPTER STARTS NOW",900,49), GOLD)
    centered(d, 760, f"GOODBYE {year}", fit_font(d,f"GOODBYE {year}",900,132), WHITE)
    centered(d, 950, f"HELLO {int(year)+1}", fit_font(d,f"HELLO {int(year)+1}",900,145), GOLD)
    centered(d, 1190, "🥂  NEW DREAMS. NEW MEMORIES.  ✨", fit_font(d,"NEW DREAMS. NEW MEMORIES.",880,53), WHITE)
    centered(d, 1320, closing[:34].upper(), fit_font(d,closing[:34].upper(),860,52), (190,220,255))
    centered(d, 1580, "MAKE EVERY MOMENT COUNT", font(56), WHITE)
    centered(d, 1745, "WITH LOVE, FROM REWINDLY", font(32), GOLD)
    return im


def make_memory_poster(files, year):
    canvas=Image.new("RGB", (1080,1350), (15,18,42))
    d=ImageDraw.Draw(canvas)
    d.text((55,35), f"{year}  •  MY YEAR IN MOMENTS", font=font(54), fill=GOLD)
    thumbs=[]
    for f in files[:6]:
        try:
            f.seek(0); im=Image.open(f).convert('RGB'); im=ImageOps.fit(im,(310,350)); thumbs.append(im)
        except Exception: pass
    if thumbs:
        for i,im in enumerate(thumbs):
            x=55+(i%3)*330; y=150+(i//3)*380
            canvas.paste(im,(x,y))
            ImageDraw.Draw(canvas).rounded_rectangle((x,y,x+310,y+350),radius=18,outline=GOLD,width=5)
    else:
        d.text((70,250), "YOUR MOMENTS BELONG HERE", font=font(45), fill=WHITE)
    d.text((55,1000), "THE LAUGHS. THE PEOPLE. THE LITTLE WINS.", font=font(40), fill=WHITE)
    d.text((55,1080), "ONE YEAR. A THOUSAND MEMORIES.", font=font(45), fill=GOLD)
    d.text((55,1220), "REWINDLY  ✦  EVERY MOMENT. ONE BEAUTIFUL STORY.", font=font(25), fill=(210,215,235))
    return canvas


def save_pil(im, path): im.save(path, format="PNG")

st.markdown("<style> .stApp{background:linear-gradient(135deg,#090d24,#171333);color:white} h1,h2,h3,p,label{color:white!important} .stButton>button{border-radius:12px;font-weight:700} </style>", unsafe_allow_html=True)
st.title("✨ Rewindly")
st.subheader("Every moment. One beautiful story.")
st.write("Turn your photos and short videos into a cinematic year recap — with bold New Year posters and optional music.")

with st.sidebar:
    st.header("🎨 Your recap")
    year=st.number_input("Recap year", min_value=2000, max_value=2100, value=2026, step=1)
    title=st.text_input("Main title", "MY YEAR. MY STORY.")
    subtitle=st.text_input("Short message", "A thousand little moments.")
    closing=st.text_input("Ending message", "WISHING YOU A BEAUTIFUL NEW YEAR")
    photo_seconds=st.slider("Seconds per photo", 1, 5, 2)
    max_video_seconds=st.slider("Maximum seconds per uploaded video", 3, 12, 6)

uploads=st.file_uploader("📸 Upload your photos and videos", type=["jpg","jpeg","png","webp","mp4","mov","m4v"], accept_multiple_files=True, help="Upload up to 50 photos and 5 short videos. Your opening and ending posters are original Rewindly artwork, not your uploaded photos.")

st.markdown("### 🎵 Optional background music")
st.caption("Music is optional. Leave this empty for a silent recap. Upload a track you have permission to use.")
music=st.file_uploader("Add your own soundtrack (optional)", type=["mp3","wav","m4a","aac"], accept_multiple_files=False)
volume=st.slider("Music volume", 0, 100, 35, disabled=(music is None))

if st.button("✨ Create my Rewindly recap", type="primary", use_container_width=True):
    if not uploads:
        st.error("Please upload at least one photo or video first.")
    elif len(uploads)>55:
        st.error("Please upload no more than 55 files (up to 50 photos and 5 videos).")
    else:
        photos=[f for f in uploads if f.type.startswith("image/")]
        videos=[f for f in uploads if f.type.startswith("video/")]
        if len(photos)>50 or len(videos)>5:
            st.error("Limit: 50 photos and 5 videos.")
        else:
            with st.spinner("Creating your posters and video..."):
                with tempfile.TemporaryDirectory() as td:
                    cover_path=os.path.join(td,"opening.png"); end_path=os.path.join(td,"ending.png")
                    cover=make_cover(year,title,subtitle); ending=make_ending(year,closing)
                    save_pil(cover,cover_path); save_pil(ending,end_path)
                    poster=make_memory_poster(photos,year)
                    poster_path=os.path.join(td,"memory_poster.jpg"); poster.save(poster_path,quality=95)
                    clips=[]
                    # 9:16 posters displayed at the beginning and end
                    clips.append(ImageClip(cover_path).with_duration(4))
                    for idx,f in enumerate(uploads):
                        ext=os.path.splitext(f.name)[1] or (".mp4" if f.type.startswith("video/") else ".jpg")
                        fp=os.path.join(td,f"media_{idx}{ext}")
                        f.seek(0)
                        with open(fp,"wb") as out: out.write(f.read())
                        try:
                            if f.type.startswith("image/"):
                                im=Image.open(fp).convert("RGB")
                                im=ImageOps.fit(im,(W,H),method=Image.Resampling.LANCZOS)
                                ip=os.path.join(td,f"photo_{idx}.jpg"); im.save(ip,quality=92)
                                clips.append(ImageClip(ip).with_duration(photo_seconds))
                            else:
                                vc=VideoFileClip(fp)
                                if vc.duration>max_video_seconds:
                                    vc=vc.subclipped(0,max_video_seconds)
                                vc=vc.without_audio().resized(height=H)
                                # center crop to vertical canvas
                                if vc.w>W: vc=vc.cropped(x_center=vc.w/2,width=W)
                                else: vc=vc.resized(width=W)
                                if vc.h>H: vc=vc.cropped(y_center=vc.h/2,height=H)
                                clips.append(vc)
                        except Exception as e:
                            st.warning(f"Skipped {f.name}: {e}")
                    clips.append(ImageClip(end_path).with_duration(5))
                    if len(clips)<3:
                        st.error("No supported media could be processed.")
                    else:
                        final=concatenate_videoclips(clips,method="compose")
                        if music is not None:
                            try:
                                music_path=os.path.join(td,"soundtrack"+os.path.splitext(music.name)[1])
                                music.seek(0)
                                with open(music_path,"wb") as out: out.write(music.read())
                                audio=AudioFileClip(music_path)
                                if audio.duration < final.duration:
                                    # Loop short music to cover the whole recap
                                    from moviepy.audio.AudioClip import concatenate_audioclips
                                    loops=[]; remaining=final.duration
                                    while remaining>0:
                                        part=audio.subclipped(0,min(audio.duration,remaining))
                                        loops.append(part); remaining-=part.duration
                                    audio=concatenate_audioclips(loops)
                                else:
                                    audio=audio.subclipped(0,final.duration)
                                final=final.with_audio(audio.with_volume_scaled(volume/100))
                            except Exception as e:
                                st.warning(f"Music could not be added; creating a silent video instead. Details: {e}")
                        video_path=os.path.join(td,"rewindly_recap.mp4")
                        final.write_videofile(video_path,fps=24,codec="libx264",audio_codec="aac" if final.audio else None, preset="ultrafast",logger=None)
                        st.success("Your Rewindly recap is ready!")
                        st.video(video_path)
                        with open(video_path,"rb") as vf: st.download_button("⬇️ Download recap video (MP4)",vf.read(),file_name=f"Rewindly_{year}_Recap.mp4",mime="video/mp4",use_container_width=True)
                        st.image(cover,caption="Opening poster",use_container_width=True)
                        st.image(poster,caption="Your memory poster",use_container_width=True)
                        st.image(ending,caption="New Year ending poster",use_container_width=True)
                        for path,name,mime in [(cover_path,f"Rewindly_{year}_Opening.png","image/png"),(poster_path,f"Rewindly_{year}_Memories.jpg","image/jpeg"),(end_path,f"Rewindly_{year}_New_Year.png","image/png")]:
                            with open(path,"rb") as imgf: st.download_button(f"⬇️ Download {name}",imgf.read(),file_name=name,mime=mime)
                        final.close()
                        for c in clips:
                            try: c.close()
                            except Exception: pass

st.caption("Tip: Use your own licensed music. Rewindly does not provide copyrighted songs.")





