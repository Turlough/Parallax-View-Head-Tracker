import QtQuick
import QtQuick3D
import QtQuick3D.Helpers
import QtQuick3D.Particles3D

// The window is the sooty glass door of a cast iron stove, with the fire
// burning behind it. The firebox widens and narrows to fit the window.
Portal {
    id: scene

    readonly property real wall: halfWidth + 3      // inside of the side walls
    readonly property real back: -42
    readonly property real floorY: -18
    readonly property real roofY: 20

    // Fires flicker unevenly: slow surges, with quick shivers on top
    readonly property real flicker: 1 + 0.10 * Math.sin(time * 2.1) * Math.sin(time * 0.83 + 1)
                                      + 0.07 * Math.sin(time * 7.3 + 2 * Math.sin(time * 1.9))
                                      + 0.05 * Math.sin(time * 13.7 + 3 * Math.sin(time * 3.1))

    environment: ExtendedSceneEnvironment {
        backgroundMode: SceneEnvironment.Color
        clearColor: "black"
        antialiasingMode: SceneEnvironment.MSAA
        antialiasingQuality: SceneEnvironment.High
        tonemapMode: SceneEnvironment.TonemapModeFilmic
        glowEnabled: true
        glowStrength: 1.0
        glowIntensity: 0.55
        glowBloom: 0.0
        glowHDRMinimumValue: 0.9
        glowLevel: ExtendedSceneEnvironment.GlowLevel.Two | ExtendedSceneEnvironment.GlowLevel.Three
                   | ExtendedSceneEnvironment.GlowLevel.Four | ExtendedSceneEnvironment.GlowLevel.Five
        glowQualityHigh: true
        glowUseBicubicUpscale: true
        ditheringEnabled: true
    }

    // ---- Firelight ------------------------------------------------------

    PointLight {                        // the flames, moving about as they burn
        position: Qt.vector3d(3 * Math.sin(scene.time * 1.7) + 1.2 * Math.sin(scene.time * 6.1),
                              2 + 1.5 * Math.sin(scene.time * 2.9), -19 + 1.5 * Math.sin(scene.time * 2.3))
        color: "#ff8a36"
        brightness: 3.4 * scene.flicker
        linearFade: 2
        quadraticFade: 10
        castsShadow: true
        shadowMapQuality: Light.ShadowMapQualityMedium
        shadowFactor: 80
        shadowBias: 10
        softShadowQuality: Light.PCF8
        pcfFactor: 1.2
    }
    PointLight {                        // the coals, steadier and redder
        position: Qt.vector3d(0, -9, -10)
        color: "#ff4a14"
        brightness: 1.1 + 0.2 * Math.sin(scene.time * 0.9)
        linearFade: 3
        quadraticFade: 12
    }

    PointLight {                        // a little light from your side of the glass
        position: Qt.vector3d(-20, 24, 40)
        color: "#a8c0ff"
        brightness: 0.25
        linearFade: 2
    }

    // ---- The firebox ----------------------------------------------------

    PrincipledMaterial {
        id: iron
        baseColorMap: Texture { source: "../assets/iron.jpg"; scaleU: 2; scaleV: 2; generateMipmaps: true; mipFilter: Texture.Linear }
        normalMap: Texture { source: "../assets/iron_normal.png"; scaleU: 2; scaleV: 2; generateMipmaps: true; mipFilter: Texture.Linear }
        normalStrength: 0.7
        metalness: 0.35
        roughness: 0.52
    }

    Model {                             // back wall
        source: "#Cube"
        position: Qt.vector3d(0, 0, scene.back - 1)
        scale: Qt.vector3d(scene.wall / 50, 0.44, 0.02)
        materials: iron
    }
    Model {
        position: Qt.vector3d(0, 2.5, scene.back)
        geometry: mesh.fireback(46, 30)
        materials: iron
    }
    Model {                             // floor
        source: "#Cube"
        position: Qt.vector3d(0, scene.floorY - 1, scene.back / 2)
        scale: Qt.vector3d(scene.wall / 50, 0.02, 0.5)
        materials: iron
    }
    Model {                             // baffle, sloping up towards the glass
        source: "#Cube"
        position: Qt.vector3d(0, scene.roofY - 1, scene.back / 2 - 4)
        eulerRotation.x: -9
        scale: Qt.vector3d(scene.wall / 50, 0.016, 0.38)
        materials: iron
    }
    Repeater3D {
        model: 2
        Node {
            id: sideWall
            required property int index
            x: (index ? 1 : -1) * scene.wall
            Model {
                source: "#Cube"
                position: Qt.vector3d(sideWall.index ? 1 : -1, 0, scene.back / 2)
                scale: Qt.vector3d(0.02, 0.44, 0.5)
                materials: iron
            }
            Repeater3D {                // cast ribs
                model: 9
                Model {
                    required property int index
                    source: "#Cylinder"
                    position: Qt.vector3d(0, 0, -5 - index * 4.4)
                    scale: Qt.vector3d(0.016, 0.42, 0.016)
                    materials: iron
                }
            }
        }
    }

    // ---- The door frame, around the edge of the glass -------------------

    Repeater3D {
        model: 2
        Node {
            id: frame
            required property int index
            readonly property int side: index ? 1 : -1
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(frame.side * (scene.halfWidth + 0.1), 0, -1.6)
                scale: Qt.vector3d(0.026, 0.4, 0.03)
                castsShadows: false
                materials: iron
            }
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, frame.side * (scene.halfHeight + 0.1), -1.6)
                eulerRotation.z: 90
                scale: Qt.vector3d(0.026, scene.wall / 50, 0.03)
                castsShadows: false
                materials: iron
            }
        }
    }

    // ---- The grate that keeps the logs off the glass --------------------

    Node {
        position: Qt.vector3d(0, scene.floorY, -6)
        Model {
            source: "#Cylinder"
            y: 6.2
            eulerRotation.z: 90
            scale: Qt.vector3d(0.010, scene.wall / 50, 0.010)
            materials: iron
        }
        Repeater3D {
            id: bars
            model: Math.floor(scene.wall * 2 / 4.6)
            Model {
                required property int index
                x: (index - (bars.count - 1) / 2) * 4.6
                geometry: mesh.lathe("0 0, 0.6 0, 0.6 0.5, 0.4 0.8, 0.4 5.6, 0.62 5.8, 0.62 6.6, 0.35 6.9, 0.3 7.1, "
                             + "0.55 7.5, 0.5 8.0, 0.25 8.4, 0 8.6", 20)
                materials: iron
            }
        }
    }

    // ---- Wood and coals -------------------------------------------------

    Texture {
        id: fireNoise
        source: "../assets/fire_noise.png"
        tilingModeHorizontal: Texture.Repeat
        tilingModeVertical: Texture.Repeat
    }
    CustomMaterial {
        id: charred
        property real time: scene.time
        property real strength: 0.85 + 0.15 * scene.flicker
        property real ashiness: 0.7
        property TextureInput noiseMap: TextureInput { texture: fireNoise }
        shadingMode: CustomMaterial.Shaded
        fragmentShader: "embers.frag"
    }

    Model {
        position: Qt.vector3d(0, scene.floorY, -23)
        geometry: mesh.emberBed(66, 34, 4)
        castsShadows: false
        materials: charred
    }
    Model {
        position: Qt.vector3d(-2, -11.4, -14.5)
        eulerRotation: Qt.vector3d(20, 4, 1)
        geometry: mesh.burntLog(3.2, 38, 1)
        materials: charred
    }
    Model {
        position: Qt.vector3d(3, -10.6, -29)
        eulerRotation: Qt.vector3d(100, -6, -2)
        geometry: mesh.burntLog(3.7, 42, 2)
        materials: charred
    }
    Model {                             // laid across the other two
        position: Qt.vector3d(-3, -5.2, -21.5)
        eulerRotation: Qt.vector3d(-30, 38, 5)
        geometry: mesh.burntLog(2.7, 31, 3)
        materials: charred
    }
    Model {
        position: Qt.vector3d(12, -5.6, -21)
        eulerRotation: Qt.vector3d(60, -52, -9)
        geometry: mesh.burntLog(2.1, 24, 5)
        materials: charred
    }

    // ---- Flames ---------------------------------------------------------

    Model {
        id: flames
        readonly property vector3d low: Qt.vector3d(-24, -15, -38)
        readonly property vector3d high: Qt.vector3d(24, 19, -8)
        source: "#Cube"
        position: low.plus(high).times(0.5)
        scale: high.minus(low).times(0.01)
        castsShadows: false
        receivesShadows: false
        materials: CustomMaterial {
            property real time: scene.time
            property real strength: scene.flicker
            property real base: -13
            property real tall: 27
            property real middle: -22
            property vector2d spread: Qt.vector2d(19, 11)
            property vector3d boxMin: flames.low
            property vector3d boxMax: flames.high
            property TextureInput noiseMap: TextureInput { texture: fireNoise }
            shadingMode: CustomMaterial.Unshaded
            vertexShader: "fire.vert"
            fragmentShader: "fire.frag"
            sourceBlend: CustomMaterial.One
            destinationBlend: CustomMaterial.OneMinusSrcAlpha
            depthDrawMode: Material.NeverDepthDraw
        }
    }

    // ---- Sparks ---------------------------------------------------------

    ParticleSystem3D {
        startTime: 3000
        SpriteParticle3D {
            id: spark
            sprite: Texture { source: "../assets/dust.png" }
            maxAmount: 160
            color: "#ff9a3c"
            colorVariation: Qt.vector4d(0, 0.25, 0.1, 0.3)
            particleScale: 0.34
            blendMode: SpriteParticle3D.Screen
            billboard: true
            fadeInDuration: 100
            fadeOutDuration: 900
        }
        ParticleEmitter3D {
            id: sparks
            particle: spark
            position: Qt.vector3d(0, -11, -21)
            shape: ParticleShape3D { type: ParticleShape3D.Cube; extents: Qt.vector3d(16, 2, 9) }
            emitRate: 16
            lifeSpan: 2200
            lifeSpanVariation: 1100
            particleScaleVariation: 0.2
            velocity: VectorDirection3D { direction: Qt.vector3d(0, 13, 1); directionVariation: Qt.vector3d(5, 6, 5) }
        }
        Timer {                         // now and then a log pops
            // (Not emitBursts, which crashes Qt 6.12 when the scene closes)
            running: true
            repeat: true
            interval: 5000
            onTriggered: {
                sparks.burst(15 + 25 * Math.random(), 150)
                interval = 3000 + 7000 * Math.random()
            }
        }
        Wander3D {
            particles: [spark]
            uniqueAmount: Qt.vector3d(2.5, 1, 2.5)
            uniquePace: Qt.vector3d(0.7, 0.5, 0.7)
            uniqueAmountVariation: 0.6
            uniquePaceVariation: 0.6
        }
    }

    // ---- Soot on the glass itself ---------------------------------------

    Model {
        source: "#Rectangle"
        z: -0.05
        scale: Qt.vector3d(scene.halfWidth / 50, scene.halfHeight / 50, 1)
        castsShadows: false
        materials: PrincipledMaterial {
            lighting: PrincipledMaterial.NoLighting
            alphaMode: PrincipledMaterial.Blend
            baseColorMap: Texture { source: "../assets/soot.png" }
        }
    }
}
