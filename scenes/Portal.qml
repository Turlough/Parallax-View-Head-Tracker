import QtQuick
import QtQuick3D

// A View3D that treats the window as a pane of glass, for scenes to build on.
//
// The glass is the plane z = 0, centred on the origin and always 34 units high.
// Anything at z < 0 is behind it; anything at z > 0 is in the room with you.
// The camera sits where the viewer's eyes are, with a lopsided frustum whose
// edges pass exactly through the edges of the window.
View3D {
    id: portal

    property real cmPerPixel: 0.025
    property real time: 0               // seconds, for scenes to animate with

    readonly property real halfHeight: 17
    readonly property real halfWidth: halfHeight * width / Math.max(height, 1)
    readonly property real unitsPerCm: 2 * halfHeight / Math.max(height * cmPerPixel, 1)

    // Moves the camera off the point between the eyes, in cm
    property vector3d eyeShift: Qt.vector3d(0, 0, 0)

    // Head position in cm, glided between webcam frames
    property vector3d glide: Qt.vector3d(0, 0, 60)
    readonly property vector3d eye: Qt.vector3d((glide.x + eyeShift.x) * unitsPerCm,
                                                (glide.y + eyeShift.y) * unitsPerCm,
                                                Math.max(glide.z, 25) * unitsPerCm)

    // Drawing every pixel of a big screen is too much for a mid-range card
    readonly property real dpr: Screen.devicePixelRatio
    readonly property real shrink: Math.min(1, 1080 / Math.max(height * dpr, 1))
    explicitTextureWidth: Math.round(width * dpr * shrink)
    explicitTextureHeight: Math.round(height * dpr * shrink)

    camera: FrustumCamera {
        position: portal.eye
        clipNear: 5
        clipFar: 3000
        readonly property real k: clipNear / portal.eye.z
        left: (-portal.halfWidth - portal.eye.x) * k
        right: (portal.halfWidth - portal.eye.x) * k
        bottom: (-portal.halfHeight - portal.eye.y) * k
        top: (portal.halfHeight - portal.eye.y) * k
    }

    FrameAnimation {
        running: true
        onTriggered: {
            portal.time += frameTime
            const a = 1 - Math.exp(-frameTime / 0.05)
            const g = portal.glide
            portal.glide = Qt.vector3d(g.x + (head.x - g.x) * a, g.y + (head.y - g.y) * a,
                                       g.z + (head.z - g.z) * a)
        }
    }
}
