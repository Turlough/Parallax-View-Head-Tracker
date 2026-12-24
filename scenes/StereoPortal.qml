import QtQuick
import QtQuick3D

// A Portal for red-cyan glasses: the same scene drawn once for
// each eye, from where that eye really is, then combined by anaglyph.frag.
Item {
    id: stereo

    property real cmPerPixel: 0.025
    property bool swapped: false        // true if the red lens is on the right
    property bool natural: false        // the scene brings its own light background
    property real fogNear: -60          // distances behind the glass
    property real fogFar: 210
    property bool light: true           // dark on light, which hides ghosts best
    property vector3d redLight: Qt.vector3d(1, 0, 0)
    property vector3d cyanLight: Qt.vector3d(0, 1, 1)
    property real redLeak: 0            // how much red the cyan lens lets through
    property real cyanLeak: 0
    property real strength: 1           // 1 is true to life, 0 is flat
    readonly property bool isStereo: true

    readonly property real time: redEye.time
    readonly property real halfWidth: redEye.halfWidth
    readonly property real halfHeight: redEye.halfHeight
    default property alias content: world.data

    // From the point between the eyes to the right eye, following head tilt
    readonly property real halfGap: 3.15 * strength
    readonly property vector3d toRightEye: Qt.vector3d(halfGap * Math.cos(head.tilt * Math.PI / 180),
                                                       halfGap * Math.sin(head.tilt * Math.PI / 180), 0)

    component EyeView: Portal {
        anchors.fill: parent
        cmPerPixel: stereo.cmPerPixel
        importScene: world
    }
    component EyeEnvironment: SceneEnvironment {
        backgroundMode: SceneEnvironment.Color
        clearColor: stereo.natural ? "white" : "black"
        antialiasingMode: SceneEnvironment.MSAA
        antialiasingQuality: SceneEnvironment.High
        tonemapMode: SceneEnvironment.TonemapModeNone
        fog: Fog {
            enabled: true
            color: stereo.natural ? "white" : "black"
            depthEnabled: true
            depthNear: redEye.eye.z + stereo.fogNear
            depthFar: redEye.eye.z + stereo.fogFar
        }
    }

    Node { id: world }
    EyeView {                           // hidden behind the other, which reads it
        id: redEye
        eyeShift: stereo.toRightEye.times(stereo.swapped ? 1 : -1)
        environment: EyeEnvironment {}
    }
    EyeView {
        eyeShift: stereo.toRightEye.times(stereo.swapped ? -1 : 1)
        environment: EyeEnvironment {
            effects: Effect {
                property TextureInput otherEye: TextureInput {
                    texture: Texture { sourceItem: redEye }
                }
                property real light: stereo.light && !stereo.natural ? 1 : 0
                property vector3d redLight: stereo.redLight
                property vector3d cyanLight: stereo.cyanLight
                property real redLeak: stereo.redLeak
                property real cyanLeak: stereo.cyanLeak
                passes: Pass {
                    shaders: Shader {
                        stage: Shader.Fragment
                        shader: "anaglyph.frag"
                    }
                }
            }
        }
    }
}
