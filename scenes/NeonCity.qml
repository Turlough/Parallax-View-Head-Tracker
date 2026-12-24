import QtQuick
import QtQuick3D
import QtQuick3D.Helpers
import QtQuick3D.Particles3D

// A balcony high over a rainy neon street, with flying traffic that comes
// out through the glass. Lean forward or stand up to see down to the road.
Portal {
    id: scene

    readonly property int seed: 11

    environment: ExtendedSceneEnvironment {
        backgroundMode: SceneEnvironment.Color
        clearColor: "#1a0d2e"
        antialiasingMode: SceneEnvironment.MSAA
        antialiasingQuality: SceneEnvironment.High
        tonemapMode: SceneEnvironment.TonemapModeFilmic
        lightProbe: Texture { source: "../assets/city.hdr" }
        probeExposure: 0.45
        fog: Fog {
            enabled: true
            color: "#2a1547"
            depthEnabled: true
            depthNear: 60
            depthFar: 1100
            depthCurve: 0.8
            heightEnabled: true
            leastIntenseY: -40
            mostIntenseY: -230
            density: 0.8
        }
        glowEnabled: true
        glowStrength: 1.1
        glowIntensity: 0.8
        glowBloom: 0.0
        glowHDRMinimumValue: 0.9
        glowLevel: ExtendedSceneEnvironment.GlowLevel.Two | ExtendedSceneEnvironment.GlowLevel.Three
                   | ExtendedSceneEnvironment.GlowLevel.Four | ExtendedSceneEnvironment.GlowLevel.Five
        glowQualityHigh: true
        glowUseBicubicUpscale: true
        ditheringEnabled: true
    }

    // ---- Light ----------------------------------------------------------

    DirectionalLight {
        eulerRotation: Qt.vector3d(-50, 25, 0)
        color: "#8fa8ff"
        brightness: 0.25
    }
    PointLight {                        // pink from the signs on the left
        position: Qt.vector3d(-24, 6, -26)
        color: "#ff3d9a"
        brightness: 2.5
        linearFade: 3
        quadraticFade: 8
    }
    DirectionalLight {                  // light from the balcony behind you
        eulerRotation: Qt.vector3d(-20, -15, 0)
        color: "#ffd9b8"
        brightness: 0.35
    }
    PointLight {                        // cyan from those on the right
        position: Qt.vector3d(24, -4, -34)
        color: "#35d6ff"
        brightness: 2.5
        linearFade: 3
        quadraticFade: 8
    }

    // ---- The city -------------------------------------------------------

    PrincipledMaterial {
        id: neon
        lighting: PrincipledMaterial.NoLighting
        vertexColorsEnabled: true
    }
    Model {
        geometry: mesh.city("facades", scene.seed)
        materials: PrincipledMaterial {
            vertexColorsEnabled: true
            baseColorMap: Texture { source: "../assets/tower.jpg"; generateMipmaps: true; mipFilter: Texture.Linear }
            emissiveMap: Texture { source: "../assets/tower_glow.jpg"; generateMipmaps: true; mipFilter: Texture.Linear }
            emissiveFactor: Qt.vector3d(1.1, 1.1, 1.1)
            roughness: 0.7
            specularAmount: 0.35
        }
    }
    Model {
        geometry: mesh.city("masts", scene.seed)
        materials: PrincipledMaterial { vertexColorsEnabled: true; roughness: 0.5 }
    }
    Model {
        geometry: mesh.city("neon", scene.seed)
        materials: neon
    }
    Model {
        source: "#Rectangle"
        position: Qt.vector3d(0, -130, -420)
        eulerRotation.x: -90
        scale: Qt.vector3d(3.6, 10, 1)
        materials: PrincipledMaterial {
            baseColor: "#05060a"
            roughness: 0.9
            emissiveFactor: Qt.vector3d(1.6, 1.5, 1.9)
            emissiveMap: Texture { source: "../assets/street.jpg"; scaleU: 4; scaleV: 7; generateMipmaps: true; mipFilter: Texture.Linear }
        }
    }

    // Signs on brackets, sticking out over the street
    component Sign: Node {
        id: sign
        property int face: 0
        property int letters: 5
        property real size: 6
        property int side: x < 0 ? -1 : 1
        property real flicker: 1
        readonly property real tall: size * (60 + 104 * letters) / 160
        Model {
            source: "#Rectangle"
            z: 0.32
            scale: Qt.vector3d(sign.size / 100, sign.tall / 100, 1)
            materials: PrincipledMaterial {
                lighting: PrincipledMaterial.NoLighting
                baseColorMap: Texture { source: "../assets/sign_" + sign.face + ".jpg"; generateMipmaps: true; mipFilter: Texture.Linear }
                emissiveMap: baseColorMap
                emissiveFactor: Qt.vector3d(sign.flicker, sign.flicker, sign.flicker)
            }
        }
        Model {
            source: "#Cube"
            scale: Qt.vector3d(sign.size / 100 + 0.004, sign.tall / 100 + 0.004, 0.006)
            materials: metal
        }
        Repeater3D {
            model: 2
            Model {
                required property int index
                source: "#Cube"
                position: Qt.vector3d(sign.side * (sign.size / 2 + 4), (index - 0.5) * sign.tall * 0.7, 0)
                scale: Qt.vector3d(0.08, 0.004, 0.004)
                materials: metal
            }
        }
    }
    PrincipledMaterial {
        id: metal
        baseColor: "#3a3f4a"
        metalness: 0.9
        roughness: 0.28
    }

    Sign { face: 0; letters: 7; size: 5.5; position: Qt.vector3d(-32, 6, -30) }
    Sign { face: 3; letters: 3; size: 6; position: Qt.vector3d(32, 9, -44) }
    Sign { face: 1; letters: 5; size: 8; position: Qt.vector3d(33, -20, -86) }
    Sign { face: 2; letters: 6; size: 9; position: Qt.vector3d(-32, -22, -112)
           flicker: Math.sin(scene.time * 31) * Math.sin(scene.time * 2.3) > 0.55 ? 0.15 : 1 }
    Sign { face: 4; letters: 7; size: 10; position: Qt.vector3d(-32, 22, -160) }
    Sign { face: 5; letters: 5; size: 11; position: Qt.vector3d(32, 26, -150) }
    Sign { face: 6; letters: 5; size: 14; position: Qt.vector3d(30, -10, -270) }
    Sign { face: 7; letters: 3; size: 16; position: Qt.vector3d(-30, 0, -290) }

    // A holographic globe turning above the junction
    Node {
        position: Qt.vector3d(6, 30, -215)
        y: 30 + 1.5 * Math.sin(scene.time * 0.5)
        PrincipledMaterial {
            id: hologram
            lighting: PrincipledMaterial.NoLighting
            blendMode: PrincipledMaterial.Screen
            baseColorMap: Texture { source: "../assets/hologram.jpg"; generateMipmaps: true; mipFilter: Texture.Linear }
            cullMode: Material.NoCulling
            depthDrawMode: Material.NeverDepthDraw
            opacity: 0.75
        }
        Model {
            source: "#Sphere"
            eulerRotation: Qt.vector3d(0, scene.time * 12, 18)
            scale: Qt.vector3d(0.36, 0.36, 0.36)
            materials: hologram
        }
        Model {
            geometry: mesh.torus(28, 5, 0.1, 96)
            eulerRotation: Qt.vector3d(16, scene.time * -7, 12)
            materials: hologram
        }
    }

    // ---- Traffic --------------------------------------------------------

    component Car: Node {
        id: car
        property color paint: "#30343c"
        Model {
            geometry: mesh.car("body")
            materials: PrincipledMaterial {
                vertexColorsEnabled: true
                baseColor: car.paint
                metalness: 0.15
                roughness: 0.3
                clearcoatAmount: 0.5
                // A touch of glow, so that the paint still reads at night
                emissiveFactor: Qt.vector3d(car.paint.r * 0.22, car.paint.g * 0.22, car.paint.b * 0.22)
                clearcoatRoughnessAmount: 0.05
            }
        }
        Model {
            geometry: mesh.car("lights")
            materials: neon
        }
    }

    // Each lane is a loop of evenly spaced cars, with a little wobble. Lanes
    // that come towards you run on past the glass, to z = 45.
    component Lane: Repeater3D {
        id: lane
        property real laneX: 0
        property real laneY: 0
        property real speed: 30         // towards the viewer if positive
        property real start: 0
        property real length: 700
        readonly property var paints: ["#c0142c", "#1f4fc0", "#d8dce4", "#f0a010", "#202329", "#0fa090"]
        Car {
            required property int index
            readonly property real wave: scene.time * 0.7 + index * 2.4
            paint: lane.paints[(index * 5 + Math.abs(Math.round(lane.laneX))) % 6]
            x: lane.laneX + 1.2 * Math.sin(wave)
            y: lane.laneY + 0.7 * Math.sin(wave * 1.3)
            z: 45 - lane.length + (((lane.start + index * lane.length / lane.count + scene.time * lane.speed)
                                    % lane.length) + lane.length) % lane.length
            eulerRotation: Qt.vector3d(0, lane.speed > 0 ? 0 : 180, -4 * Math.cos(wave))
        }
    }

    Lane { model: 7; laneX: -13; laneY: -7; speed: 34; start: 610 }
    Lane { model: 7; laneX: 14; laneY: -10; speed: -30; start: 660 }
    Lane { model: 9; laneX: -18; laneY: -42; speed: 46 }
    Lane { model: 9; laneX: 16; laneY: -46; speed: -42; start: 30 }
    Lane { model: 6; laneX: 9; laneY: 44; speed: 26; start: 50 }
    Lane { model: 10; laneX: -11; laneY: -112; speed: 40; start: 20 }
    Lane { model: 10; laneX: 11; laneY: -114; speed: -38; start: 60 }

    // ---- The balcony, just behind the glass -----------------------------

    Model {                             // handrail
        source: "#Cylinder"
        position: Qt.vector3d(0, -12.4, -5)
        eulerRotation.z: 90
        scale: Qt.vector3d(0.011, 1.6, 0.011)
        materials: metal
    }
    Repeater3D {
        model: 27
        Model {
            required property int index
            source: "#Cylinder"
            position: Qt.vector3d((index - 13) * 5.5, -20, -5)
            scale: Qt.vector3d(0.0045, 0.15, 0.0045)
            materials: metal
        }
    }
    Repeater3D {                        // paper lanterns along the eaves
        model: 6
        Node {
            id: lantern
            required property int index
            position: Qt.vector3d(-32.5 + index * 13, 19, -9)
            eulerRotation: Qt.vector3d(3 * Math.sin(scene.time * 1.1 + index), 0, 4 * Math.sin(scene.time * 0.9 + index * 1.7))
            Model {
                source: "#Cylinder"
                y: -1.5
                scale: Qt.vector3d(0.0012, 0.05, 0.0012)
                materials: metal
            }
            Model {
                y: -7.4
                geometry: mesh.lathe("0.8 0, 1.5 0.3, 2.0 1.0, 2.2 1.8, 2.0 2.6, 1.5 3.3, 0.8 3.6", 32)
                materials: PrincipledMaterial { baseColor: "#6a0d08"; roughness: 0.7; emissiveFactor: Qt.vector3d(0.85, 0.06, 0.015) }
            }
            Repeater3D {
                model: 2
                Model {
                    required property int index
                    y: index ? -3.9 : -7.8
                    geometry: mesh.lathe("0 0, 0.95 0, 0.95 0.5, 0 0.5", 24)
                    materials: metal
                }
            }
            Model {                     // tassel
                source: "#Cylinder"
                y: -8.8
                scale: Qt.vector3d(0.0025, 0.02, 0.0025)
                materials: PrincipledMaterial { baseColor: "#d99a2b" }
            }
        }
    }

    // ---- Rain, on both sides of the glass --------------------------------

    ParticleSystem3D {
        startTime: 2000
        SpriteParticle3D {
            id: drop
            sprite: Texture { source: "../assets/rain.png" }
            maxAmount: 2200
            color: "#38a8c8ff"
            particleScale: 3.6
            blendMode: SpriteParticle3D.Screen
            billboard: true
        }
        ParticleEmitter3D {
            particle: drop
            position: Qt.vector3d(0, 60, -55)
            shape: ParticleShape3D { type: ParticleShape3D.Cube; extents: Qt.vector3d(60, 8, 80) }
            emitRate: 1400
            lifeSpan: 1300
            particleScaleVariation: 1.4
            velocity: VectorDirection3D { direction: Qt.vector3d(-3, -95, 0); directionVariation: Qt.vector3d(1, 12, 1) }
        }
    }
}
