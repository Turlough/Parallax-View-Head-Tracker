import QtQuick
import QtQuick3D

// Shapes made of glowing rods, hung at different depths, for 3D glasses.
// Whatever comes out of the screen stays clear of the window's edges, since
// being cut off by the frame would spoil the illusion.
StereoPortal {
    id: scene

    component Rods: PrincipledMaterial {
        property real glow: 0.5
        baseColor: "white"
        roughness: 0.6
        emissiveFactor: Qt.vector3d(glow, glow, glow)
    }
    Rods { id: bright; glow: 0.35 }
    Rods { id: dim; glow: 0.05; baseColor: "#808080" }

    DirectionalLight {
        eulerRotation: Qt.vector3d(-40, -30, 0)
        brightness: 0.9
    }

    // ---- The room: a grid running back from the edges of the window -----

    Model {
        readonly property int columns: Math.max(2, 2 * Math.round(scene.halfWidth / 8.5))
        geometry: mesh.gridRoom(columns, 4, 8, 8.5)
        scale: Qt.vector3d(scene.halfWidth / (columns * 4.25), 1, 1)
        materials: dim
    }

    // ---- Solids within solids, in the middle ----------------------------

    Node {
        position: Qt.vector3d(0, 1, -17)
        Model {
            geometry: mesh.wireframe("dodecahedron", 11.5, 0.42)
            eulerRotation: Qt.vector3d(scene.time * 7, scene.time * 11, 0)
            materials: bright
        }
        Model {
            geometry: mesh.wireframe("octahedron", 6, 0.38)
            eulerRotation: Qt.vector3d(scene.time * 13, scene.time * -17, 0)
            materials: bright
        }
        Model {
            source: "#Sphere"
            scale: Qt.vector3d(0.03, 0.03, 0.03)
            materials: bright
        }
    }

    // ---- Satellites, which swing out through the glass and back ---------

    Repeater3D {
        model: ["cube", "tetrahedron", "octahedron", "icosahedron"]
        Model {
            id: satellite
            required property int index
            required property string modelData
            readonly property real angle: scene.time * 0.32 + index * Math.PI / 2
            position: Qt.vector3d(20 * Math.sin(angle), 1 - 8.5 * Math.cos(angle), -17 + 29 * Math.cos(angle))
            geometry: mesh.wireframe(modelData, 3.1, 0.30)
            eulerRotation: Qt.vector3d(scene.time * 31, scene.time * (23 + index * 6), 0)
            materials: bright
        }
    }

    // ---- A line of posts down each side, as a depth gauge ---------------

    Repeater3D {
        model: 12
        Node {
            id: post
            required property int index
            position: Qt.vector3d((index % 2 ? 1 : -1) * scene.halfWidth * 0.72, -17, -6 - 11 * Math.floor(index / 2))
            Model {
                source: "#Cylinder"
                y: 4
                scale: Qt.vector3d(0.004, 0.08, 0.004)
                materials: bright
            }
            Model {
                source: "#Sphere"
                y: 8.6
                scale: Qt.vector3d(0.016, 0.016, 0.016)
                materials: bright
            }
        }
    }
}
