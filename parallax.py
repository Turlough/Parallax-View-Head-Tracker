from direct.showbase.ShowBase import ShowBase
from panda3d.core import AmbientLight, PointLight
from panda3d.core import LVector3

from direct.task import Task

from math import pi, atan2, exp


import cv2


class Paralax(ShowBase):

    startX = 0.0
    startY = -50.0
    startZ = 30.0

    x = startX
    y = startY
    z = startZ

    # Latest measured head position, which x, y, z ease towards
    targetX = startX
    targetY = startY
    targetZ = startZ

    # Smoothing time constants, in seconds: larger is steadier but laggier.
    # Distance (y) is the noisiest measurement, so it gets more smoothing.
    smoothXZ = 0.1
    smoothY = 0.25

    # Trial and error found these to be acceptable scale factors
    scaleX = 1 / 20
    scaleY = 1 / 2
    scaleZ = 1 / 15

    # The scale factors above assume face coordinates in a 300x300 frame
    frameSize = 300

    model = "models/face_detection_yunet_2026may.onnx"
    minConfidence = 0.7

    def __init__(self):
        ShowBase.__init__(self)

        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            raise SystemExit("Could not open the webcam")

        width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.detector = cv2.FaceDetectorYN.create(
            self.model, "", (width, height), self.minConfidence)

        self.scene = self.loader.loadModel('models/abstractroom')
        self.scene.reparentTo(self.render)

        self.scene.setPos(-10, 100, 0)

        self.shaderenable = 1
        self.scene.setShaderAuto()

        # Add ambient light
        alight = AmbientLight('alight')
        alight.setColor((0.1, 0.11, 0.11, 1))
        alnp = self.render.attachNewNode(alight)
        self.scene.setLight(alnp)

        # Add point light.
        plight = PointLight('plight')
        plight.setColor((1, 1, 1, 1))
        plight.setAttenuation(LVector3(0.1, 0.02, 0))
        plnp = self.render.attachNewNode(plight)
        plnp.setPos(-27, 100, 0)
        self.scene.setLight(plnp)
        # Create a sphere to denote the light
        sphere = self.loader.loadModel("models/icosphere")
        sphere.reparentTo(plnp)

        self.taskMgr.add(self.display, 'Display')

        print("%.1f, %.1f, %.1f" % (self.x, self.y, self.z))

    def findFace(self):

        ok, frame = self.cap.read()
        if not ok:
            return

        _, faces = self.detector.detect(frame)

        if faces is not None:

            # Each face is: box x, y, w, h, then x, y pairs for the right eye,
            # left eye, nose and mouth corners, then the confidence score.
            face = faces[0]
            height, width = frame.shape[:2]
            unitX = self.frameSize / width
            unitZ = self.frameSize / height

            # Track the point midway between the eyes
            centerX = (face[4] + face[6]) / 2 * unitX
            centerZ = (face[5] + face[7]) / 2 * unitZ
            w = face[2] * unitX

            self.targetX = self.startX - centerX * self.scaleX
            self.targetZ = self.startZ - centerZ * self.scaleZ
            # we use the width of the face to estimate distance.
            self.targetY = self.startY + w * self.scaleY

            print("%.1f, %.1f, %.1f" % (self.targetX, self.targetY, self.targetZ))

    def smooth(self):

        # Exponential smoothing, scaled by frame time so that it behaves the
        # same at any frame rate.
        dt = self.clock.getDt()
        blendXZ = 1 - exp(-dt / self.smoothXZ)
        blendY = 1 - exp(-dt / self.smoothY)

        self.x += (self.targetX - self.x) * blendXZ
        self.y += (self.targetY - self.y) * blendY
        self.z += (self.targetZ - self.z) * blendXZ

    def display(self, task):

        self.camera.setPos(self.x, self.y, self.z)
        rads = atan2(self.y, self.x)
        degs = 0
        degs = 180 * rads / pi
        degs += 100
        self.camera.setHpr(degs, 0, 0)
        self.findFace()
        self.smooth()

        return Task.cont


if __name__ == '__main__':

    app = Paralax()
    app.run()
