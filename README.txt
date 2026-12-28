# Rewindly MVP

## Windows setup

1. Install Python 3.11 (or Python 3.10+).
2. Extract this folder.
3. Open Command Prompt in this folder.
4. Run:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

5. The app should open in your browser at http://localhost:8501.

## First test
Use 5 JPG/PNG photos first. Then test a short MP4 video.
The first version creates:
- A 1080 x 1350 JPG poster
- A 1080 x 1920 MP4 recap

## Notes
- This is a local MVP, not yet a public production service.
- Uploaded media is processed temporarily during the app session.
- The first version does not yet provide AI scene understanding, face recognition, automatic date extraction, user accounts, payments, cloud storage, or licensed music.
- Video processing can be demanding. Start with small files and short clips.
