# VARIX Simple Talking Avatar

A simple 3D talking avatar using Three.js and Ready Player Me.

## Files

### `index.html`
- Main HTML file
- Loads Three.js library from CDN
- Loads GLTF loader for 3D models
- Creates a container for the 3D scene
- Includes `avatar.js` script

### `avatar.js`
- Loads Ready Player Me avatar GLB model
- Displays avatar in Three.js scene
- Plays audio from `../backend/output/speech.wav`
- Finds mouth morph target in the avatar
- Opens mouth when audio plays
- Closes mouth when audio stops
- Simple smooth animation for mouth open/close

## Setup

1. **Update Avatar URL:**
   - Open `avatar.js`
   - Replace `AVATAR_URL` with your Ready Player Me GLB URL:
   ```javascript
   const AVATAR_URL = 'https://models.readyplayer.me/YOUR_AVATAR_ID.glb';
   ```

2. **Place Audio File:**
   - Make sure `speech.wav` exists at: `backend/output/speech.wav`
   - This is where the backend TTS will save audio files

3. **Serve Files:**
   - Serve `index.html` through a web server (not file://)
   - You can use Python's HTTP server:
     ```bash
     cd frontend
     python -m http.server 8080
     ```
   - Or serve through your backend (FastAPI can serve static files)

## Usage

1. Open `index.html` in a browser
2. Avatar will load automatically
3. Audio will auto-play after 2 seconds (for testing)
4. To play audio manually, use: `playAudio()` in browser console

## How It Works

1. **Three.js Scene:** Creates a 3D scene with camera and lights
2. **Avatar Loading:** Loads GLB model using GLTFLoader
3. **Mouth Detection:** Searches for common mouth morph target names
4. **Audio Playback:** Plays WAV file using HTML5 Audio API
5. **Mouth Animation:** Smoothly interpolates mouth open/close based on audio state

## Notes

- Very simple implementation - just basic mouth open/close
- No lip-sync - mouth opens when audio plays, closes when it stops
- Works with Ready Player Me avatar morph targets
- Beginner-friendly code with comments

