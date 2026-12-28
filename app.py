import io, os, random, tempfile

import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageOps
from moviepy import ImageClip, VideoFileClip, AudioFileClip, concatenate_videoclips, concatenate_audioclips

st.set_page_config(page_title="Rewindly | Your Year, Your Story", page_icon="✨", layout="wide")

W, H = 1080, 1920
BG, GOLD, WHITE = (10, 13, 34), (255, 205, 105), (255, 255, 255)
IMAGE_TYPES = ["jpg", "jpeg", "png", "webp"]


def font(size):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except OSError:
        try:
            return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", size)
        except OSError:
            return ImageFont.load_default(size=size)


def centered(d, y, text, size, fill=WHITE, max_width=920):
    """Draw centred text, shrinking it until it fits."""
    while size > 24 and d.textlength(text, font=font(size)) > max_width:
        size -= 2
    d.text((W / 2, y), text, font=font(size), fill=fill, anchor="ma")


def load_photo(file):
    file.seek(0)
    return ImageOps.exif_transpose(Image.open(file)).convert("RGB")  # fixes rotated phone photos


def make_poster(top, big, message, footer, photo=None, seed=7):
    """Fixed template: only the text and the centre photo change."""
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    rnd = random.Random(seed)
    for _ in range(170):
        x, y, r = rnd.randint(20, W - 20), rnd.randint(20, H - 20), rnd.randint(2, 7)
        d.ellipse((x - r, y - r, x + r, y + r),
                  fill=rnd.choice([GOLD, (255, 120, 160), (110, 205, 255), (210, 170, 255)]))
    d.rounded_rectangle((35, 35, W - 35, H - 35), radius=50, outline=GOLD, width=6)
    centered(d, 120, top.upper(), 60, GOLD)
    centered(d, 215, big.upper(), 150)

    box = (110, 440, 970, 1420)
    size = (box[2] - box[0], box[3] - box[1])
    if photo is not None:
        mask = Image.new("L", size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0], size[1]), radius=50, fill=255)
        im.paste(ImageOps.fit(photo, size, method=Image.Resampling.LANCZOS), box[:2], mask)
    else:
        d.rounded_rectangle(box, radius=50, fill=(23, 27, 62))
        centered(d, 900, "YOUR PHOTO HERE", 48, (170, 180, 220))
    d.rounded_rectangle(box, radius=50, outline=GOLD, width=9)

    centered(d, 1510, message.upper(), 58)
    centered(d, 1640, footer.upper(), 42, (190, 220, 255))
    centered(d, 1800, "REWINDLY", 30, GOLD)
    return im


def poster_section(label, key, defaults, seed):
    """Controls and preview for one poster. Returns the finished 1080x1920 image."""
    controls, preview = st.columns([2, 1])
    with controls:
        ready = st.file_uploader(f"Option A: upload a finished {label} poster", IMAGE_TYPES, key=f"{key}_ready")
        st.caption("Option B: design it below (ignored if you upload a finished poster).")
        photo = st.file_uploader("Centre photo", IMAGE_TYPES, key=f"{key}_photo")
        names = ["Top line", "Big title", "Message", "Bottom line"]
        texts = [st.text_input(n, v, key=f"{key}_{i}", max_chars=45)
                 for i, (n, v) in enumerate(zip(names, defaults))]
    try:
        if ready:
            poster = ImageOps.pad(load_photo(ready), (W, H), color=BG)  # no cropping
        else:
            poster = make_poster(*texts, photo=load_photo(photo) if photo else None, seed=seed)
    except Exception as e:
        st.error(f"Could not read that image: {e}")
        poster = make_poster(*texts, seed=seed)
    with preview:
        st.image(poster, caption=f"{label.title()} poster", use_container_width=True)
        buf = io.BytesIO()
        poster.save(buf, "PNG")
        st.download_button(f"⬇️ Download {label} poster", buf.getvalue(),
                           file_name=f"Rewindly_{label}.png", mime="image/png", key=f"{key}_dl")
    return poster


def save_upload(file, folder, name):
    path = os.path.join(folder, name + os.path.splitext(file.name)[1].lower())
    with open(path, "wb") as out:
        out.write(file.getvalue())
    return path


def create_video(front, back, media, music, volume, photo_seconds, video_seconds):
    with tempfile.TemporaryDirectory() as td:
        opened, clips = [], []
        front_path, back_path = os.path.join(td, "front.png"), os.path.join(td, "back.png")
        front.save(front_path)
        back.save(back_path)
        clips.append(ImageClip(front_path).with_duration(4))

        for i, f in enumerate(media):
            try:
                if f.type.startswith("image/"):
                    path = os.path.join(td, f"photo_{i}.jpg")
                    ImageOps.fit(load_photo(f), (W, H)).save(path, quality=92)
                    clips.append(ImageClip(path).with_duration(photo_seconds))
                else:
                    source = VideoFileClip(save_upload(f, td, f"video_{i}"), audio=False)
                    opened.append(source)
                    clip = source.subclipped(0, min(source.duration, video_seconds))
                    clip = clip.resized(max(W / clip.w, H / clip.h))
                    clips.append(clip.cropped(x_center=clip.w / 2, y_center=clip.h / 2,
                                              width=W, height=H))
            except Exception as e:
                st.warning(f"Skipped {f.name}: {e}")

        clips.append(ImageClip(back_path).with_duration(5))
        final = concatenate_videoclips(clips, method="compose")

        if music:
            try:
                audio = AudioFileClip(save_upload(music, td, "music"))
                opened.append(audio)
                if audio.duration < final.duration:
                    audio = concatenate_audioclips([audio] * (int(final.duration // audio.duration) + 1))
                audio = audio.subclipped(0, final.duration)
                final = final.with_audio(audio.with_volume_scaled(volume / 100))
            except Exception as e:
                st.warning(f"Music could not be added, so the video is silent: {e}")

        out = os.path.join(td, "recap.mp4")
        final.write_videofile(out, fps=24, codec="libx264", audio_codec="aac", preset="ultrafast",
                              temp_audiofile=os.path.join(td, "temp.m4a"),
                              ffmpeg_params=["-pix_fmt", "yuv420p"], logger=None)
        with open(out, "rb") as vf:
            data = vf.read()
        for c in [final, *clips, *opened]:
            c.close()
        return data


st.markdown("<style>.stApp{background:linear-gradient(135deg,#090d24,#171333)} "
            "h1,h2,h3,p,label{color:white!important} button p{color:inherit!important} "
            ".stButton>button,.stDownloadButton>button{border-radius:12px;font-weight:700;"
            "background:#ffcd69;color:#191630}</style>", unsafe_allow_html=True)
st.title("✨ Rewindly")
st.subheader("Every moment. One beautiful story.")

with st.sidebar:
    st.header("🎨 Your recap")
    year = int(st.number_input("Recap year", 2000, 2100, 2026))
    photo_seconds = st.slider("Seconds per photo", 1, 5, 2)
    video_seconds = st.slider("Maximum seconds per video", 3, 12, 6)

st.markdown("### 1. Front poster (plays first)")
front = poster_section("front", "front",
                       ["Your year in", str(year), "My year. My story.", "A thousand little moments"], 12)

st.markdown("### 2. Back poster (plays last)")
back = poster_section("back", "back",
                      [f"Goodbye {year}", f"Hello {year + 1}", "New dreams. New memories.",
                       "Wishing you a beautiful New Year"], 31)

st.markdown("### 3. Your memories")
media = st.file_uploader("📸 Photos and short videos (up to 50 photos and 5 videos)",
                         IMAGE_TYPES + ["mp4", "mov", "m4v"], accept_multiple_files=True)
music = st.file_uploader("🎵 Background music (optional)", ["mp3", "wav", "m4a", "aac"])
volume = st.slider("Music volume", 0, 100, 35, disabled=music is None)

if st.button("✨ Create my Rewindly recap", use_container_width=True):
    photo_count = sum(f.type.startswith("image/") for f in media)
    if not media:
        st.error("Please upload at least one photo or video.")
    elif photo_count > 50 or len(media) - photo_count > 5:
        st.error("Limit: 50 photos and 5 videos.")
    else:
        st.session_state.pop("video", None)
        with st.spinner("Creating your video..."):
            try:
                st.session_state.video = create_video(front, back, media, music, volume,
                                                      photo_seconds, video_seconds)
            except Exception as e:
                st.error(f"Could not create the video: {e}")

if "video" in st.session_state:
    st.success("Your recap is ready! Create it again after changing anything.")
    st.video(st.session_state.video)
    st.download_button("⬇️ Download recap (MP4)", st.session_state.video,
                       file_name=f"Rewindly_{year}_Recap.mp4", mime="video/mp4",
                       use_container_width=True)

st.caption("Use only music you have permission to use.")





