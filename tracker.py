"""Webcam head tracking: where the viewer's eyes are, in centimetres."""

import time
from math import atan2, degrees, pi, radians, tan
from pathlib import Path

import cv2
import numpy as np
from PyQt6.QtCore import QObject, QThread, pyqtProperty, pyqtSignal, pyqtSlot

MODEL = Path(__file__).parent / "models" / "face_detection_yunet_2026may.onnx"

FACE_WIDTH_CM = 15.0            # typical width of a YuNet face box
WEBCAM_FOV = radians(60)        # horizontal field of view of a typical webcam
MIN_CONFIDENCE = 0.5            # 3D glasses can bring a face down to about 0.7


class OneEuroFilter:
    """Smooths heavily when the head is still, lightly when it moves.

    `cutoff` (Hz) sets how steady it is at rest: lower is steadier but laggier.
    `beta` sets how quickly it lets go once there is real movement.
    See https://gery.casiez.net/1euro/
    """

    def __init__(self, cutoff, beta):
        self.cutoff = np.array(cutoff)
        self.beta = np.array(beta)
        self.value = None

    @staticmethod
    def blend(cutoff, dt):
        return 1 - np.exp(-2 * pi * cutoff * dt)

    def __call__(self, sample, dt):
        if self.value is None:
            self.value = sample
            self.speed = np.zeros_like(sample)
        else:
            speed = (sample - self.previous) / dt
            self.speed = self.speed + (speed - self.speed) * self.blend(1.0, dt)
            cutoff = self.cutoff + self.beta * np.abs(self.speed)
            self.value = self.value + (sample - self.value) * self.blend(cutoff, dt)
        self.previous = sample
        return self.value


class Camera(QThread):
    """Reads the webcam in the background, so that it never holds up drawing."""

    measured = pyqtSignal(float, float, float, float)    # x, y, z, tilt
    status = pyqtSignal(str)

    def run(self):
        capture = cv2.VideoCapture(0)
        if not capture.isOpened():
            self.status.emit("No webcam found, so the view will not follow you")
            return
        capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        focal = width / 2 / tan(WEBCAM_FOV / 2)
        detector = cv2.FaceDetectorYN.create(str(MODEL), "", (width, height), MIN_CONFIDENCE)

        # Distance (z) is the noisiest measurement, so it is smoothed the most
        smooth = OneEuroFilter(cutoff=[0.9, 0.9, 0.4, 0.6], beta=[0.15, 0.15, 0.03, 0.02])
        last = time.monotonic()
        message = None
        while not self.isInterruptionRequested():
            ok, frame = capture.read()
            if not ok:
                self.msleep(50)
                continue
            _, faces = detector.detect(frame)
            now = time.monotonic()
            if faces is not None:
                # Follow the biggest face: box x, y, w, h, then x, y of each eye
                x, y, w, h, ax, ay, bx, by = max(faces, key=lambda f: f[2])[:8]
                z = focal * FACE_WIDTH_CM / w
                # The webcam faces the viewer, so their right is its left
                sample = np.array([-((ax + bx) / 2 - width / 2) * z / focal,
                                   -((ay + by) / 2 - height / 2) * z / focal, z,
                                   degrees(atan2(by - ay, bx - ax))])
                self.measured.emit(*map(float, smooth(sample, now - last)))
                last = now
            seen = now - last < 1.0
            text = "Tracking" if seen else "Looking for your face…"
            if text != message:
                message = text
                self.status.emit(text)
        capture.release()


class Head(QObject):
    """The viewer's eyes relative to the middle of the window, for QML to read."""

    moved = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._centre = None
        self._position = (0.0, 0.0, 60.0)
        self._tilt = 0.0

    @pyqtSlot(float, float, float, float)
    def measure(self, x, y, z, tilt=0.0):
        # Webcams are never quite level or central, so take the first sighting
        # as looking straight on. Recentre does the same again.
        if self._centre is None:
            self._centre = (x, y)
        self.place(x - self._centre[0], y - self._centre[1], z, tilt)

    def place(self, x, y, z, tilt=0.0):
        self._position = (x, y, z)
        self._tilt = tilt
        self.moved.emit()

    def recentre(self):
        self._centre = None

    @pyqtProperty(float, notify=moved)
    def x(self):
        return self._position[0]

    @pyqtProperty(float, notify=moved)
    def y(self):
        return self._position[1]

    @pyqtProperty(float, notify=moved)
    def z(self):
        return self._position[2]

    @pyqtProperty(float, notify=moved)
    def tilt(self):
        """Lean of the head in degrees, positive if the right eye is higher."""
        return self._tilt
