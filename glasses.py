"""Settings for red-cyan 3D glasses, and the window for calibrating them.

What the screen shows is  red * R + cyan * C,  where R and C are the brightness
of each eye's picture, and red and cyan are the colours that suit each lens.
Each lens lets a little of the wrong colour by, which appears as a ghost, so
that much is taken back out of the other picture. scenes/anaglyph.frag does the
same sums for the 3D view.
"""

from PyQt6.QtCore import QObject, QRectF, QSettings, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QGridLayout, QLabel, QSizePolicy,
                             QSlider, QVBoxLayout, QWidget)

DEFAULTS = {
    "swapped": False,       # red lens on the right eye
    "gentle": False,        # half the depth
    "light": True,          # dark shapes on a light background, which hides ghosts
    "redLevel": 100, "redHue": 0, "redLeak": 17,          # leak is in thousandths
    "cyanLevel": 100, "cyanHue": 0, "cyanLeak": 0,
}


class Glasses(QObject):
    """The settings, kept between runs."""

    changed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._store = QSettings("Parallax", "Parallax")
        self._values = {k: self._store.value("glasses/" + k, v, type(v)) for k, v in DEFAULTS.items()}

    def __getitem__(self, name):
        return self._values[name]

    def set(self, name, value, save=True):
        self._values[name] = value
        if save:
            self.save()
        self.changed.emit()

    def save(self):
        for name, value in self._values.items():
            self._store.setValue("glasses/" + name, value)
        self._store.sync()

    def colours(self):
        """Linear RGB of each eye's light. Hue adds a little of a neighbouring
        colour to the red, or shifts the cyan towards green or blue."""
        red, cyan = self["redHue"] / 100, self["cyanHue"] / 100
        r, c = self["redLevel"] / 100, self["cyanLevel"] / 100
        return ((r, r * max(red, 0) * 0.3, r * max(-red, 0) * 0.3),
                (0.0, c * min(1 + cyan, 1), c * min(1 - cyan, 1)))

    def mix(self, red_view, cyan_view):
        """The screen colour where the two pictures have these brightnesses."""
        a, b = self["redLeak"] / 1000, self["cyanLeak"] / 1000
        c = (1 - a) * cyan_view + a * (1 - red_view)
        r = (1 - b) * red_view + b * (1 - cyan_view)
        red, cyan = self.colours()
        return QColor.fromRgbF(*(min(r * x + c * y, 1) ** (1 / 2.2) for x, y in zip(red, cyan)))


class Target(QWidget):
    """Blinking shapes that only one eye should be able to see."""

    def __init__(self, glasses, lens):
        super().__init__()
        self.glasses, self.lens, self.shown = glasses, lens, True
        self.setMinimumSize(560, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        glasses.changed.connect(self.update)
        timer = QTimer(self, interval=700)
        timer.timeout.connect(self.blink)
        timer.start()

    def blink(self):
        self.shown = not self.shown
        self.update()

    def paintEvent(self, event):
        paper = 1.0 if self.glasses["light"] else 0.0
        ink = 1 - paper
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), self.glasses.mix(paper, paper))
        if not self.shown:
            return
        painter.setBrush(self.glasses.mix(*((ink, paper) if self.lens == "red" else (paper, ink))))
        painter.setPen(Qt.PenStyle.NoPen)
        w, h = self.width(), self.height()
        size = min(w / 4, h * 0.6)
        top = (h - size) / 2
        painter.drawEllipse(QRectF(w * 0.2 - size / 2, top, size, size))
        painter.drawRect(QRectF(w * 0.5 - size / 2, top, size, size))
        for i in range(6):
            painter.drawRect(QRectF(w * 0.8 - size / 2 + i * size / 5.5, top, size / 16, size))


class CalibrateDialog(QDialog):
    """Sliders for making one lens's colour vanish when seen through the other."""

    TEXT = {
        "red": ("Hiding red from the cyan lens",
                "Close the eye behind the <b>red</b> lens, and look through the <b>cyan</b> one.",
                "purer red to pink", "purer red to orange"),
        "cyan": ("Hiding cyan from the red lens",
                 "Close the eye behind the <b>cyan</b> lens, and look through the <b>red</b> one.",
                 "towards green", "towards blue"),
    }

    def __init__(self, glasses, lens, parent=None):
        super().__init__(parent)
        self.glasses = glasses
        title, eye, low, high = self.TEXT[lens]
        self.setWindowTitle(title)
        self.names = [lens + "Leak", lens + "Level", lens + "Hue"]
        self.before = {name: glasses[name] for name in self.names}

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"{eye}<br>Move the sliders until the blinking shapes are as faint as "
                                "you can get them. The 3D scene follows as you go."))
        layout.addWidget(Target(glasses, lens), 1)
        grid = QGridLayout()
        layout.addLayout(grid)
        self.sliders = {}
        rows = (("Leak", "Ghost removal", 0, 100, lambda v: f"{v / 10:.1f}%"),
                ("Level", "Brightness", 20, 100, lambda v: f"{v}%"),
                ("Hue", "Hue", -100, 100,
                 lambda v: "pure" if v == 0 else f"{abs(v)} {(high if v > 0 else low).split(' to ')[-1]}"))
        for row, (part, label, least, most, describe) in enumerate(rows):
            slider = QSlider(Qt.Orientation.Horizontal, minimum=least, maximum=most)
            value = QLabel(minimumWidth=130)
            slider.valueChanged.connect(lambda v, n=lens + part, out=value, d=describe:
                                        (out.setText(d(v)), glasses.set(n, v, save=False)))
            slider.setValue(glasses[lens + part])
            value.setText(describe(glasses[lens + part]))
            self.sliders[lens + part] = slider
            for column, widget in enumerate((QLabel(label), slider, value)):
                grid.addWidget(widget, row, column)

        Button = QDialogButtonBox.StandardButton
        buttons = QDialogButtonBox(Button.Save | Button.Cancel | Button.RestoreDefaults)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        buttons.button(Button.RestoreDefaults).clicked.connect(
            lambda: [self.sliders[name].setValue(DEFAULTS[name]) for name in self.names])
        layout.addWidget(buttons)

    def accept(self):
        self.glasses.save()
        super().accept()

    def reject(self):
        for name, value in self.before.items():
            self.glasses.set(name, value, save=False)
        super().reject()
