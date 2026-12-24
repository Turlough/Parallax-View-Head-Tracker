import QtQuick
import QtQuick3D

// A path through bare trees in thick fog, for 3D glasses. Everything fades to
// white with distance, which suits red-cyan lenses: ghosts show least there.
StereoPortal {
    id: scene

    natural: true
    fogNear: 0
    fogFar: 260

    readonly property var layout: mesh.forestLayout(5)

    DirectionalLight {                  // a dull white sky
        eulerRotation: Qt.vector3d(-68, 25, 0)
        ambientColor: "#5a5a5a"
        brightness: 0.75
    }
    DirectionalLight {                  // brighter fog behind the trees
        eulerRotation: Qt.vector3d(-15, 195, 0)
        brightness: 0.35
    }

    component Bark: PrincipledMaterial {
        baseColorMap: Texture { source: "../assets/bark.jpg"; generateMipmaps: true; mipFilter: Texture.Linear }
        normalMap: Texture { source: "../assets/bark_normal.png"; generateMipmaps: true; mipFilter: Texture.Linear }
        roughness: 0.95
        specularAmount: 0.1
    }
    Bark { id: bark }

    // ---- Ground and trees -----------------------------------------------

    Model {
        geometry: mesh.forestFloor()
        materials: PrincipledMaterial {
            baseColorMap: Texture { source: "../assets/litter.jpg"; generateMipmaps: true; mipFilter: Texture.Linear }
            roughness: 1
            specularAmount: 0
        }
    }
    Model {
        geometry: mesh.ferns(8)
        materials: PrincipledMaterial {
            baseColor: "#5c5c5c"
            vertexColorsEnabled: true
            roughness: 0.8
            specularAmount: 0.2
            cullMode: Material.NoCulling
        }
    }
    Repeater3D {
        model: scene.layout
        Model {
            required property var modelData
            position: Qt.vector3d(modelData.x, modelData.y, modelData.z)
            eulerRotation: Qt.vector3d(0, modelData.turn, modelData.lean)
            scale: Qt.vector3d(modelData.size, modelData.size, modelData.size)
            geometry: mesh.tree(modelData.kind)
            materials: bark
        }
    }

    // ---- A bough that reaches out through the glass, with a robin on it --

    Node {
        eulerRotation.z: 0.5 * Math.sin(scene.time * 0.7)
        pivot: Qt.vector3d(31.5, 10.5, -17)
        position: pivot

        Model {
            geometry: mesh.bough(3)
            materials: bark
        }
        Node {
            id: robin
            position: Qt.vector3d(8.7, 6.35, 6.4)
            eulerRotation.y: -28
            scale: Qt.vector3d(1.15, 1.15, 1.15)

            // Glances about: holds still, then snaps to somewhere new
            property real look: 0
            property real nod: 0
            Behavior on look { NumberAnimation { duration: 130 } }
            Behavior on nod { NumberAnimation { duration: 130 } }
            Timer {
                running: true
                repeat: true
                interval: 900
                onTriggered: {
                    robin.look = -65 + 130 * Math.random()
                    robin.nod = -12 + 28 * Math.random()
                    interval = 500 + 2200 * Math.random()
                }
            }

            component Feathers: PrincipledMaterial { roughness: 0.9; specularAmount: 0.1 }
            Feathers { id: brown; baseColor: "#3a3a3a" }
            Feathers { id: breast; baseColor: "#8a8a8a" }
            Feathers { id: belly; baseColor: "#e8e8e8" }
            Feathers { id: black; baseColor: "#060606"; roughness: 0.2 }

            component Ball: Model { source: "#Sphere" }
            Ball { scale: Qt.vector3d(0.021, 0.021, 0.028); eulerRotation.x: -28; materials: brown }
            Ball { position: Qt.vector3d(0, -0.20, 0.22); scale: Qt.vector3d(0.0195, 0.0185, 0.023); eulerRotation.x: -28; materials: belly }
            Ball { position: Qt.vector3d(0, 0.38, 0.55); scale: Qt.vector3d(0.0185, 0.0175, 0.016); materials: breast }
            Repeater3D {
                model: [-1, 1]
                Node {
                    required property int modelData
                    Ball {              // folded wing
                        position: Qt.vector3d(modelData * 0.92, 0.02, -0.35)
                        scale: Qt.vector3d(0.005, 0.0125, 0.0235)
                        eulerRotation: Qt.vector3d(-32, modelData * -7, 0)
                        materials: brown
                    }
                    Model {             // leg
                        source: "#Cylinder"
                        position: Qt.vector3d(modelData * 0.36, -1.2, 0.25)
                        scale: Qt.vector3d(0.0009, 0.0075, 0.0009)
                        materials: black
                    }
                }
            }
            Model {                     // tail
                source: "#Cube"
                position: Qt.vector3d(0, -0.35, -1.95)
                scale: Qt.vector3d(0.0062, 0.0012, 0.018)
                eulerRotation.x: -20 + 6 * Math.max(0, Math.sin(scene.time * 2.3)) * Math.sin(scene.time * 11)
                materials: brown
            }
            Node {                      // head
                position: Qt.vector3d(0, 1.22, 0.62)
                eulerRotation: Qt.vector3d(robin.nod, robin.look, 0)
                Ball { scale: Qt.vector3d(0.0155, 0.0148, 0.0158); materials: brown }
                Ball { position: Qt.vector3d(0, -0.13, 0.17); scale: Qt.vector3d(0.0138, 0.0128, 0.0132); materials: breast }
                Model {
                    source: "#Cone"
                    position: Qt.vector3d(0, -0.02, 0.76)
                    eulerRotation.x: 90
                    scale: Qt.vector3d(0.0026, 0.0055, 0.0026)
                    materials: black
                }
                Ball { position: Qt.vector3d(0.52, 0.16, 0.48); scale: Qt.vector3d(0.0024, 0.0024, 0.0024); materials: black }
                Ball { position: Qt.vector3d(-0.52, 0.16, 0.48); scale: Qt.vector3d(0.0024, 0.0024, 0.0024); materials: black }
            }
        }
    }

    // ---- Leaves drifting down, on both sides of the glass ---------------

    Repeater3D {
        model: 34
        Model {
            id: leaf
            required property int index
            function scatter(n) { return (index * n + 0.37) % 1 }      // evenly spread, 0 to 1
            readonly property real depth: 14 - 74 * scatter(0.618034)
            readonly property real reach: 13 + Math.max(0, -depth) * 0.5
            readonly property real fall: (scatter(0.754878) * 46 + scene.time * (2.2 + 1.6 * scatter(0.569840))) % 46
            readonly property real swing: scene.time * (0.9 + 0.5 * scatter(0.32)) + index
            position: Qt.vector3d((scatter(0.324718) * 2 - 1) * reach + 2.4 * Math.sin(swing),
                                  26 - fall + 0.7 * Math.cos(swing * 2), depth + 1.2 * Math.cos(swing * 0.8))
            eulerRotation: Qt.vector3d(40 * Math.sin(swing + 1), scene.time * 35 + index * 50, 55 * Math.cos(swing))
            scale: Qt.vector3d(0.85, 0.85, 0.85)
            geometry: mesh.leaf()
            materials: PrincipledMaterial { baseColor: leaf.index % 3 ? "#303030" : "#6a6a6a"; roughness: 0.9; cullMode: Material.NoCulling }
        }
    }

    // ---- Banks of mist sliding between the trees ------------------------

    Repeater3D {
        model: 5
        Model {
            required property int index
            source: "#Rectangle"
            position: Qt.vector3d(30 * Math.sin(scene.time * 0.04 + index * 2), -8 + index * 2, -34 - index * 30)
            scale: Qt.vector3d(2.6 + index * 0.6, 0.26 + index * 0.08, 1)
            materials: PrincipledMaterial {
                lighting: PrincipledMaterial.NoLighting
                alphaMode: PrincipledMaterial.Blend
                opacity: 0.55
                baseColorMap: Texture { source: "../assets/mist.png" }
            }
        }
    }
}
