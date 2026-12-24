import QtQuick
import QtQuick3D

// A planet on a brass arm, geared to turn around the orrery's stem.
Node {
    id: planet

    property real orbit: 12
    property real size: 1.5             // radius
    property real armHeight: -8
    property real height: 0
    property real tilt: 15
    property real spin: 0
    property url skin
    property Material brass
    default property alias extras: globe.data

    // Arm, with a counterweight on the short end
    Model {
        source: "#Cylinder"
        x: planet.orbit / 2 - 1.5
        y: planet.armHeight
        eulerRotation.z: 90
        scale: Qt.vector3d(0.0042, (planet.orbit + 3) / 100, 0.0042)
        materials: planet.brass
    }
    Model {
        source: "#Sphere"
        position: Qt.vector3d(-3.2, planet.armHeight, 0)
        scale: Qt.vector3d(0.014, 0.014, 0.014)
        materials: planet.brass
    }
    // Upright, with a turned finial where it meets the arm
    Model {
        x: planet.orbit
        y: planet.armHeight - 0.8
        geometry: mesh.lathe("0 0, 0.35 0.1, 0.6 0.5, 0.6 1.0, 0.35 1.4, 0.45 1.7, 0.16 2.0, 0.16 " + (planet.height - planet.armHeight), 24)
        materials: planet.brass
    }
    Node {
        id: globe
        x: planet.orbit
        y: planet.height
        eulerRotation.z: planet.tilt
        Model {
            source: "#Sphere"
            scale: Qt.vector3d(planet.size / 50, planet.size / 50, planet.size / 50)
            eulerRotation.y: planet.spin
            materials: PrincipledMaterial {
                baseColorMap: Texture { source: planet.skin; generateMipmaps: true; mipFilter: Texture.Linear }
                roughness: 0.38
                clearcoatAmount: 0.6
                clearcoatRoughnessAmount: 0.08
            }
        }
    }
}
