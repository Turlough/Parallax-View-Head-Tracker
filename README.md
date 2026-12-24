# Parallax for Webcam
Your webcam tracks your head, and the view changes as if the window were a real
pane of glass with a 3D scene behind it. Lean to peer around things.

## Running
Needs a webcam and [uv](https://docs.astral.sh/uv/). From the project folder:

    uv run main.py

Sit in front of the screen and press **C** to make that the straight-on view.
**F11** switches to full screen, and **Esc** leaves it.

## Files
- `main.py`: the PyQt6 window and menus
- `tracker.py`: webcam, face detection and smoothing
- `glasses.py`: 3D glasses settings and calibration
- `geometry.py`: procedural meshes, which scenes use through `mesh`
- `scenes/Portal.qml`: the off-axis camera that every scene builds on
- `scenes/Orrery.qml`: a moonlit library with a clockwork solar system
- `scenes/NeonCity.qml`: a rainy balcony above flying traffic
- `scenes/Stove.qml`: through the glass door of a cast iron stove
- `scenes/Wireframe.qml`: floating shapes for red-cyan 3D glasses
- `scenes/Forest.qml`: a foggy wood with a robin, for the same glasses
- `scenes/StereoPortal.qml`: a `Portal` that draws one view per eye for the glasses
- `scenes/fire.frag`, `scenes/embers.frag`: the shaders for its flames and coals
- `tools/make_textures.py`: regenerates the textures in `assets/`

To add a scene, write a QML file in `scenes/` based on `Portal`, then add it to
`SCENES` in `main.py`.

## Credits
Face detection uses OpenCV's YuNet model, from
[opencv_zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) (MIT licence).
