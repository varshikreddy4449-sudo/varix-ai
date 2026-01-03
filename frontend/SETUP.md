# Quick Setup Guide

## 1. Update Avatar URL

Open `avatar.js` and replace the avatar URL:

```javascript
const AVATAR_URL = 'https://models.readyplayer.me/YOUR_AVATAR_ID.glb';
```

Replace `YOUR_AVATAR_ID` with your actual Ready Player Me avatar ID.

## 2. Make Sure Audio File Exists

The audio file should be at: `backend/output/speech.wav`

This is where your backend TTS will save audio files.

## 3. Serve the Files

You need to serve the HTML file through a web server (not file:// protocol).

### Option A: Python HTTP Server
```bash
cd frontend
python -m http.server 8080
```
Then open: http://localhost:8080

### Option B: Use Your FastAPI Backend
Your backend can serve static files. Add to `backend/main.py`:
```python
app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")
```
Then access: http://localhost:8000/frontend/

## 4. Test

1. Open the page in your browser
2. Avatar should load automatically
3. Audio auto-plays after 2 seconds (for testing)
4. Mouth should open when audio plays, close when it stops

## Troubleshooting

**Avatar doesn't load:**
- Check browser console for errors
- Verify avatar URL is correct
- Make sure GLTFLoader script loads (check Network tab)

**Audio doesn't play:**
- Check that `backend/output/speech.wav` exists
- Check browser console for errors
- Some browsers require user interaction before playing audio

**Mouth doesn't move:**
- Check console for "Found mouth morph target" message
- Ready Player Me avatars should have morph targets
- The code searches for common morph target names

**GLTFLoader error:**
- If CDN doesn't work, download GLTFLoader.js locally
- Save to `frontend/GLTFLoader.js`
- Update index.html: `<script src="GLTFLoader.js"></script>`

