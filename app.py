import calendar, math, os, tempfile
from pathlib import Path

import streamlit as st
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips, concatenate_audioclips

st.set_page_config(page_title="Rewindly | Your Year, Your Story", page_icon="✨", layout="wide")

W, H = 1080, 1920
FOLDER = Path(__file__).parent
IMAGE_TYPES = ["jpg", "jpeg", "png", "webp"]


def load_photo(file):
    file.seek(0)
    return ImageOps.exif_transpose(Image.open(file)).convert("RGB")  # fixes rotated phone photos


MONTHS = list(calendar.month_name)[1:]
TILT = 6  # degrees the white photo frames lean


def month_card(number, photo=None):
    """The month picture, with the user's photo inside its white frame."""
    frame = Image.open(FOLDER / f"month_{number:02d}.png").convert("RGBA")
    frame = frame.resize((W, round(frame.height * W / frame.width)), Image.Resampling.LANCZOS)
    window = frame.getchannel("A").point(lambda a: 255 if a < 128 else 0).getbbox()
    bw, bh = window[2] - window[0], window[3] - window[1]
    c, n = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
    w = int((bw * c - bh * n) / (c * c - n * n)) + 16
    h = int((bh * c - bw * n) / (c * c - n * n)) + 16
    card = Image.new("RGBA", frame.size, (224, 228, 246, 255))
    if photo is None:
        card.alpha_composite(frame)
        return card.convert("RGB")
    tilted = ImageOps.fit(photo, (w, h)).convert("RGBA").rotate(TILT, Image.Resampling.BICUBIC, expand=True)
    card.alpha_composite(tilted, ((window[0] + window[2] - tilted.width) // 2,
                                  (window[1] + window[3] - tilted.height) // 2))
    card.alpha_composite(frame)
    return card.convert("RGB")


def month_slide(number, photo):
    card = month_card(number, photo)
    slide = ImageOps.fit(card, (W, H)).filter(ImageFilter.GaussianBlur(30))
    slide = ImageEnhance.Brightness(slide).enhance(0.55)
    slide.paste(card, (0, (H - card.height) // 2))
    return slide


def save_upload(file, folder, name):
    path = os.path.join(folder, name + os.path.splitext(file.name)[1].lower())
    with open(path, "wb") as out:
        out.write(file.getvalue())
    return path


def create_video(front, back, months, music, volume, photo_seconds):
    with tempfile.TemporaryDirectory() as td:
        opened, clips = [], []
        front_path, back_path = os.path.join(td, "front.png"), os.path.join(td, "back.png")
        front.save(front_path)
        back.save(back_path)
        clips.append(ImageClip(front_path).with_duration(4))

        for number, files in months.items():
            for i, f in enumerate(files):
                try:
                    path = os.path.join(td, f"month_{number}_{i}.jpg")
                    month_slide(number, load_photo(f)).save(path, quality=92)
                    clips.append(ImageClip(path).with_duration(photo_seconds))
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
    photo_seconds = st.slider("Seconds per photo", 1, 5, 2)

front_file, back_file = FOLDER / "front.png", FOLDER / "back.png"
if not (front_file.exists() and back_file.exists()):
    st.error("Upload front.png and back.png to GitHub next to app.py.")
    st.stop()
front = Image.open(front_file).convert("RGB").resize((W, H))
back = Image.open(back_file).convert("RGB").resize((W, H))

st.markdown("### 📅 Add a photo to each month")
months = {}
columns = st.columns(3)
for number, name in enumerate(MONTHS, 1):
    with columns[(number - 1) % 3]:
        picture = st.empty()  # frame stays above its upload button
        file = st.file_uploader(f"{name} photo", IMAGE_TYPES, key=f"m{number}")
        photo = None
        if file:
            try:
                photo = load_photo(file)
                months[number] = [file]
            except Exception as e:
                st.error(f"Could not read that image: {e}")
        picture.image(month_card(number, photo), use_container_width=True)

music = st.file_uploader("🎵 Background music (optional)", ["mp3", "wav", "m4a", "aac"])
volume = st.slider("Music volume", 0, 100, 35, disabled=music is None)

if st.button("✨ Create my Rewindly recap", use_container_width=True):
    if not months:
        st.error("Please add a photo to at least one month.")
    else:
        st.session_state.pop("video", None)
        with st.spinner("Creating your video..."):
            try:
                st.session_state.video = create_video(front, back, months, music, volume,
                                                      photo_seconds)
            except Exception as e:
                st.error(f"Could not create the video: {e}")

if "video" in st.session_state:
    st.success("Your recap is ready! Create it again after changing anything.")
    st.video(st.session_state.video)
    st.download_button("⬇️ Download recap (MP4)", st.session_state.video,
                       file_name=f"Rewindly_2026_Recap.mp4", mime="video/mp4",
                       use_container_width=True)

st.caption("Use only music you have permission to use.")





