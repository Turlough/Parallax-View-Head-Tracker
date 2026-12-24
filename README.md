# Paralax for Webcam
OpenCV face tracking controls the camera view on a 3D scene.
As the viewer's head moves, the perspective on the scene changes accordingly.
This gives a pseudo-3D effect of being able to peer behind things,
by moving your head.

## Running
Needs a webcam and [uv](https://docs.astral.sh/uv/). From the project folder:

    uv run parallax.py

Face detection uses OpenCV's YuNet model, from
[opencv_zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) (MIT licence).
