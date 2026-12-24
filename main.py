"""Parallax: a head-tracked window into a 3D scene."""

import signal
import sys
from pathlib import Path

from PyQt6.QtCore import QTimer, QUrl
from PyQt6.QtGui import QAction, QActionGroup, QKeySequence, QSurfaceFormat, QVector3D
from PyQt6.QtQuick3D import QQuick3D
from PyQt6.QtQuickWidgets import QQuickWidget
from PyQt6.QtWidgets import QApplication, QMainWindow

from geometry import MeshFactory
from glasses import CalibrateDialog, Glasses
from tracker import Camera, Head

SCENES = {
    "The Orrery": "Orrery.qml",
    "Neon City": "NeonCity.qml",
    "The Stove": "Stove.qml",
    "Wireframe (3D glasses)": "Wireframe.qml",
    "Foggy Forest (3D glasses)": "Forest.qml",
}
SCENE_DIR = Path(__file__).parent / "scenes"


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Parallax")
        self.resize(1280, 800)

        self.head = Head()
        self.glasses = Glasses()
        self.meshes = MeshFactory()
        self.view = QQuickWidget()
        self.view.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.view.rootContext().setContextProperty("head", self.head)
        self.view.rootContext().setContextProperty("mesh", self.meshes)
        self.setCentralWidget(self.view)
        self.buildMenus()
        self.showScene(next(iter(SCENES)))

        self.camera = Camera()
        self.camera.measured.connect(self.head.measure)
        self.camera.status.connect(self.statusBar().showMessage)
        self.camera.start()

    def buildMenus(self):
        scenes = self.menuBar().addMenu("&Scene")
        group = QActionGroup(self)
        for name in SCENES:
            action = scenes.addAction(name)
            action.setCheckable(True)
            action.setChecked(not group.actions())
            action.triggered.connect(lambda _, name=name: self.showScene(name))
            group.addAction(action)

        view = self.menuBar().addMenu("&View")
        recentre = QAction("&Recentre on me", self, shortcut="C")
        recentre.triggered.connect(self.head.recentre)
        self.fullScreen = QAction("&Full screen", self, shortcut="F11", checkable=True)
        self.fullScreen.toggled.connect(self.setFullScreen)
        leave = QAction(self, shortcut=QKeySequence("Esc"))
        leave.triggered.connect(lambda: self.fullScreen.setChecked(False))
        view.addActions([recentre, self.fullScreen])

        self.glassesMenu = self.menuBar().addMenu("3D &glasses")
        for name, text, key in (("light", "&Light background", "L"),
                                ("swapped", "Red lens on the &right", "S"),
                                ("gentle", "Gentler &depth", "G")):
            action = self.glassesMenu.addAction(text)
            action.setShortcut(key)
            action.setCheckable(True)
            action.setChecked(self.glasses[name])
            action.toggled.connect(lambda on, name=name: self.glasses.set(name, on))
        self.addActions(self.glassesMenu.actions())
        calibrate = self.glassesMenu.addMenu("&Calibrate")
        for lens in ("red", "cyan"):
            action = calibrate.addAction(f"&{lens.capitalize()}…")
            action.triggered.connect(lambda _, lens=lens: CalibrateDialog(self.glasses, lens, self).show())
        self.glasses.changed.connect(self.updateGlasses)

        # Shortcuts must also work while the menu bar is hidden
        self.addActions([recentre, self.fullScreen, leave])

    def showScene(self, name):
        self.view.setSource(QUrl.fromLocalFile(str(SCENE_DIR / SCENES[name])))
        for error in self.view.errors():
            print(error.toString(), file=sys.stderr)
        self.updateScale()
        self.updateGlasses()

    def updateGlasses(self):
        """Pass the glasses menu on to the scene, if it is one that uses them."""
        root = self.view.rootObject()
        stereo = bool(root and root.property("isStereo"))
        for action in self.glassesMenu.actions():
            action.setEnabled(stereo)
        if stereo:
            red, cyan = self.glasses.colours()
            root.setProperty("redLight", QVector3D(*red))
            root.setProperty("cyanLight", QVector3D(*cyan))
            root.setProperty("redLeak", self.glasses["redLeak"] / 1000)
            root.setProperty("cyanLeak", self.glasses["cyanLeak"] / 1000)
            root.setProperty("light", self.glasses["light"])
            root.setProperty("swapped", self.glasses["swapped"])
            root.setProperty("strength", 0.5 if self.glasses["gentle"] else 1.0)

    def setFullScreen(self, on):
        self.menuBar().setVisible(not on)
        self.statusBar().setVisible(not on)
        self.showFullScreen() if on else self.showNormal()

    def updateScale(self):
        """Tell the scene how big the window really is, for true perspective."""
        screen, root = self.screen(), self.view.rootObject()
        if root and screen.physicalSize().height() > 0:
            cm = screen.physicalSize().height() / 10 / screen.geometry().height()
            root.setProperty("cmPerPixel", cm)

    def moveEvent(self, event):
        super().moveEvent(event)
        self.updateScale()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.updateScale()

    def closeEvent(self, event):
        self.camera.requestInterruption()
        self.camera.wait(3000)
        self.view.setSource(QUrl())     # drop the scene before the objects it uses
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    QSurfaceFormat.setDefaultFormat(QQuick3D.idealSurfaceFormat())
    window = MainWindow()
    window.show()

    # Let Ctrl+C in the terminal close the window, once any drawing has finished
    signal.signal(signal.SIGINT, lambda *_: QTimer.singleShot(0, window.close))
    wake = QTimer(interval=200)
    wake.timeout.connect(lambda: None)
    wake.start()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
