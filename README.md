# Clean Path · Clubhead Ribbon Tracker

A clean, single-purpose broadcast-style golf swing **Club Path Tracker** built with Streamlit and OpenCV (`opencv-python-headless`).

## How It Works
1. **The Marker:** Stick a small strip of bright **Neon Green, Neon Orange, Hot Pink, or Bright Yellow** tape on the clubhead.
2. **Calibration:** Pick the matching tape preset in the sidebar (and fine-tune Hue, Saturation, and Brightness with the live HSV Isolation Mask preview if needed).
3. **Broadcast Ribbon:** The app tracks the tape centroid frame-by-frame and paints a smooth, glowing, tapered Catmull-Rom ribbon trailing the clubhead — zero manual alignment and zero ghost clutter.
4. **Export:** Watch the tracked video right in your browser and download the **MP4 video** or **Full Swing Arc PNG** snapshot.

## Local Run & Tests
```powershell
pip install -r requirements.txt
streamlit run swing_lab_app.py
py -m unittest discover -s tests -v
```

## Streamlit Cloud Deployment
- **Repository:** `g3ffr0-netizen/rusty-swing-lab`
- **Branch:** `main`
- **Main file path:** `swing_lab_app.py`
