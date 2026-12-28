import os, tempfile
from pathlib import Path

import streamlit as st
from PIL import Image, ImageOps
from moviepy import ImageClip, VideoFileClip, AudioFileClip, concatenate_videoclips, concatenate_audioclips

st.set_page_config(page_title="Rewindly | Your Year, Your Story", page_icon="✨", layout="wide")

W, H = 1080, 1920
FOLDER = Path(__file__).parent
IMAGE_TYPES = ["jpg", "jpeg", "png", "webp"]


def load_photo(file):
    file.seek(0)
    return ImageOps.exif_transpose(Image.open(file)).convert("RGB")  # fixes rotated phone photos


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
    photo_seconds = st.slider("Seconds per photo", 1, 5, 2)
    video_seconds = st.slider("Maximum seconds per video", 3, 12, 6)

front_file, back_file = FOLDER / "front.png", FOLDER / "back.png"
if not (front_file.exists() and back_file.exists()):
    st.error("Upload front.png and back.png to GitHub next to app.py.")
    st.stop()
front = Image.open(front_file).convert("RGB").resize((W, H))
back = Image.open(back_file).convert("RGB").resize((W, H))

st.markdown("### Your memories")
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
                       file_name=f"Rewindly_2026_Recap.mp4", mime="video/mp4",
                       use_container_width=True)

st.caption("Use only music you have permission to use.")





