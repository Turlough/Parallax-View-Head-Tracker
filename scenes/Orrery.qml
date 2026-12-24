import QtQuick
import QtQuick3D
import QtQuick3D.Helpers
import QtQuick3D.Particles3D

// A moonlit astronomer's library, with a clockwork solar system by the glass.
Portal {
    id: scene

    property real time: 0
    FrameAnimation {
        running: true
        onTriggered: scene.time += frameTime
    }

    readonly property real floorY: -20
    readonly property int bays: 8
    readonly property real bay: 28

    environment: ExtendedSceneEnvironment {
        backgroundMode: SceneEnvironment.Color
        clearColor: "#02030a"
        antialiasingMode: SceneEnvironment.MSAA
        antialiasingQuality: SceneEnvironment.High
        tonemapMode: SceneEnvironment.TonemapModeFilmic
        lightProbe: Texture { source: "../assets/hall.hdr" }
        probeExposure: 0.4
        aoEnabled: true
        aoStrength: 60
        aoDistance: 6
        glowEnabled: true
        glowStrength: 1.1
        glowIntensity: 0.9
        glowBloom: 0.0
        glowHDRMinimumValue: 0.9
        glowLevel: ExtendedSceneEnvironment.GlowLevel.Two | ExtendedSceneEnvironment.GlowLevel.Three
                   | ExtendedSceneEnvironment.GlowLevel.Four | ExtendedSceneEnvironment.GlowLevel.Five
        glowQualityHigh: true
        glowUseBicubicUpscale: true
        ditheringEnabled: true
    }

    // ---- Materials ------------------------------------------------------

    PrincipledMaterial {
        id: brass
        baseColor: "#d9a441"
        metalness: 1
        roughness: 0.2
    }
    PrincipledMaterial {
        id: darkBrass
        baseColor: "#8a5a24"
        metalness: 1
        roughness: 0.34
    }
    PrincipledMaterial {
        id: stone
        baseColorMap: Texture { source: "../assets/stone.jpg"; scaleU: 0.04; scaleV: 0.04; generateMipmaps: true; mipFilter: Texture.Linear }
        normalMap: Texture { source: "../assets/stone_normal.png"; scaleU: 0.04; scaleV: 0.04; generateMipmaps: true; mipFilter: Texture.Linear }
        normalStrength: 0.6
        roughness: 0.75
    }
    PrincipledMaterial {
        id: vaultPaint
        baseColor: "#16244a"
        roughness: 0.7
        cullMode: Material.NoCulling
    }

    // ---- Light ----------------------------------------------------------

    PointLight {                        // the orrery's sun
        position: sun.scenePosition
        color: "#ffc27a"
        brightness: 3.2
        linearFade: 3
        quadraticFade: 10
        castsShadow: true
        shadowMapQuality: Light.ShadowMapQualityMedium
        shadowFactor: 80
        shadowBias: 12
        softShadowQuality: Light.PCF8
        pcfFactor: 0.6
    }
    PointLight {                        // light from the viewer's own room
        position: Qt.vector3d(-22, 26, 46)
        color: "#cfdcff"
        brightness: 0.7
        linearFade: 1
        quadraticFade: 6
    }
    DirectionalLight {                  // moonlight down the length of the hall
        eulerRotation: Qt.vector3d(-14, 174, 0)
        color: "#7fa4ff"
        brightness: 0.16
    }
    Repeater3D {
        model: 4
        PointLight {
            required property int index
            position: Qt.vector3d(index % 2 ? 37 : -37, 10, -28 - 84 * Math.floor(index / 2))
            color: "#ff9d4a"
            brightness: 1.9 + 0.15 * Math.sin(scene.time * 7 + index * 2) * Math.sin(scene.time * 3.1 + index)
            linearFade: 4
            quadraticFade: 8
        }
    }

    // ---- The hall -------------------------------------------------------

    Model {
        source: "#Rectangle"
        castsShadows: false
        position: Qt.vector3d(0, scene.floorY, -100)
        eulerRotation.x: -90
        scale: Qt.vector3d(1.12, 2.8, 1)
        materials: PrincipledMaterial {
            baseColorMap: Texture { source: "../assets/floor.jpg"; scaleU: 8; scaleV: 20; generateMipmaps: true; mipFilter: Texture.Linear }
            normalMap: Texture { source: "../assets/floor_normal.png"; scaleU: 8; scaleV: 20; generateMipmaps: true; mipFilter: Texture.Linear }
            normalStrength: 0.4
            roughness: 0.16
        }
        receivesReflections: true
    }
    ReflectionProbe {
        position: Qt.vector3d(0, -4, -45)
        boxSize: Qt.vector3d(112, 78, 340)
        boxOffset: Qt.vector3d(0, 22, -30)
        parallaxCorrection: true
        quality: ReflectionProbe.High
        refreshMode: ReflectionProbe.FirstFrame     // every frame halves the frame rate
    }

    Node {                              // barrel vault, with gilded stars
        position: Qt.vector3d(0, 25, -98)
        eulerRotation.x: -90
        Model {
            castsShadows: false
            geometry: mesh.lathe("32 126, 32 -126", 64, 180)
            materials: vaultPaint
        }
    }
    Model {
        source: "#Sphere"
        castsShadows: false
        materials: PrincipledMaterial { baseColor: "#ffcf70"; emissiveFactor: Qt.vector3d(0.9, 0.6, 0.25) }
        instancing: InstanceList { instances: vaultStars.entries }
    }
    Node {
        id: vaultStars
        property list<InstanceListEntry> entries
        property Component entry: InstanceListEntry {}
        Component.onCompleted: {
            const made = []
            for (let i = 0; i < 420; ++i) {
                // Golden-ratio spacing scatters them evenly, without a visible grid
                const a = Math.PI * (0.04 + 0.92 * ((i * 0.618034) % 1))
                const s = (i % 7 === 0 ? 0.0075 : 0.0040)
                made.push(entry.createObject(vaultStars, {
                    position: Qt.vector3d(31.6 * Math.cos(a), 25 + 31.6 * Math.sin(a), 24 - 246 * i / 420),
                    scale: Qt.vector3d(s, s, s)
                }))
            }
            entries = made
        }
    }

    Repeater3D {                        // aisle walls and ceilings
        model: 2
        Node {
            required property int index
            readonly property int side: index ? 1 : -1
            Model {
                source: "#Cube"
                castsShadows: false
                position: Qt.vector3d(side * 57, 3, -98)
                scale: Qt.vector3d(0.02, 0.46, 2.52)
                materials: stone
            }
            Model {
                source: "#Cube"
                castsShadows: false
                position: Qt.vector3d(side * 44, 26, -98)
                scale: Qt.vector3d(0.28, 0.02, 2.52)
                materials: stone
            }
            Model {
                source: "#Cube"
                castsShadows: false
                position: Qt.vector3d(side * 44, 3, -223)
                scale: Qt.vector3d(0.24, 0.46, 0.02)
                materials: stone
            }
        }
    }

    Repeater3D {
        model: scene.bays * 2
        Node {
            id: bayNode
            required property int index
            readonly property int side: index % 2 ? 1 : -1
            readonly property int row: Math.floor(index / 2)
            z: -scene.bay * row

            Model {                     // column
                position: Qt.vector3d(bayNode.side * 30, scene.floorY, -scene.bay / 2)
                castsShadows: bayNode.row < 3
                geometry: mesh.lathe("0 0, 3.6 0, 3.6 1.2, 3.1 1.2, 3.4 1.5, 3.4 1.9, 3.1 2.2, 2.5 2.4, 2.3 3, "
                             + "2.35 10, 2.05 25, 2.45 25.1, 2.45 25.7, 2.1 25.8, 2.3 27, 2.8 28, "
                             + "3.5 28.7, 3.9 28.8, 3.9 30, 0 30", 48)
                materials: stone
            }
            Model {                     // gilt collar
                position: Qt.vector3d(bayNode.side * 30, scene.floorY + 25.4, -scene.bay / 2)
                castsShadows: false
                geometry: mesh.torus(2.45, 0.5, 0.5, 40)
                materials: brass
            }
            Model {                     // arch between columns
                position: Qt.vector3d(bayNode.side * 30, 10, 0)
                eulerRotation.y: 90
                castsShadows: false
                geometry: mesh.arcadeBay(28, 11, 16, 5)
                materials: stone
            }
            Model {                     // rib across the vault
                visible: bayNode.side > 0
                position: Qt.vector3d(0, 25, -scene.bay / 2)
                eulerRotation.x: -90
                castsShadows: false
                geometry: mesh.torus(31.3, 2.2, 3, 64, 180)
                materials: stone
            }
            Model {
                position: Qt.vector3d(bayNode.side * 52.5, scene.floorY, 0)
                eulerRotation.y: -90 * bayNode.side
                castsShadows: false
                geometry: mesh.bookcase(25, 36, 6, bayNode.index + 1)
                materials: PrincipledMaterial { vertexColorsEnabled: true; roughness: 0.55 }
            }

            Node {                      // hanging lantern
                position: Qt.vector3d(bayNode.side * 30, 9, 0)
                eulerRotation.x: 1.6 * Math.sin(scene.time * 0.8 + bayNode.index)
                pivot: Qt.vector3d(0, 12, 0)
                y: 21
                Model {
                    source: "#Cylinder"
                    castsShadows: false
                    y: 7
                    scale: Qt.vector3d(0.0018, 0.10, 0.0018)
                    materials: darkBrass
                }
                Model {
                    castsShadows: false
                    geometry: mesh.lathe("0 -2.6, 0.5 -2.2, 1.5 -1.9, 1.5 -1.6, 0 -1.6", 6)
                    materials: darkBrass
                }
                Model {
                    castsShadows: false
                    geometry: mesh.lathe("1.2 1.6, 1.8 1.6, 1.7 1.9, 0.6 2.9, 0.3 3.3, 0 3.4", 6)
                    materials: darkBrass
                }
                Model {
                    castsShadows: false
                    geometry: mesh.lathe("1.1 -1.6, 1.4 1.6", 6)
                    materials: PrincipledMaterial { baseColor: "black"; emissiveFactor: Qt.vector3d(2.0, 0.85, 0.2) }
                }
            }
        }
    }

    // ---- The night outside ----------------------------------------------

    Repeater3D {                        // balustrade
        model: 21
        Model {
            required property int index
            position: Qt.vector3d(-30 + index * 3, scene.floorY, -221)
            castsShadows: false
            geometry: mesh.lathe("0.9 0, 0.9 0.8, 0.4 1.2, 0.95 3.2, 0.4 6, 0.8 6.6, 0.8 7.2", 16)
            materials: stone
        }
    }
    Model {
        source: "#Cube"
        castsShadows: false
        position: Qt.vector3d(0, scene.floorY + 7.7, -221)
        scale: Qt.vector3d(0.64, 0.012, 0.03)
        materials: stone
    }
    Model {
        source: "#Rectangle"
        castsShadows: false
        position: Qt.vector3d(0, 120, -1500)
        scale: Qt.vector3d(20, 10, 1)
        materials: PrincipledMaterial {
            lighting: PrincipledMaterial.NoLighting
            baseColorMap: Texture { source: "../assets/sky.jpg" }
        }
    }
    Model {
        source: "#Sphere"
        position: Qt.vector3d(52, 122, -1000)
        scale: Qt.vector3d(0.44, 0.44, 0.44)
        eulerRotation.y: 200
        materials: PrincipledMaterial {
            lighting: PrincipledMaterial.NoLighting
            baseColor: "#c4c8d4"
            baseColorMap: Texture { source: "../assets/moon.jpg"; generateMipmaps: true; mipFilter: Texture.Linear }
        }
    }

    // ---- The orrery -----------------------------------------------------

    Node {
        id: orrery
        position: Qt.vector3d(0, 0, -21)

        Model {                         // pedestal
            y: scene.floorY
            geometry: mesh.lathe("0 0, 9 0, 9 0.8, 8.4 1, 8.6 1.4, 8.4 1.9, 6 2.2, 4 3, 2.6 4.6, 2.1 6, "
                             + "2.6 7, 3.6 7.6, 3.6 8.2, 2.4 8.6, 1.3 9, 1.1 9.4, 0 9.4", 64)
            materials: darkBrass
        }
        Model {                         // stem up to the sun
            y: -11
            geometry: mesh.lathe("0.75 0, 0.75 5.5, 1.1 5.7, 1.1 6.1, 0.35 6.4, 0.35 11", 32)
            materials: brass
        }
        Model {                         // the sun
            id: sun
            source: "#Sphere"
            y: 1
            scale: Qt.vector3d(0.052, 0.052, 0.052)
            castsShadows: false
            materials: PrincipledMaterial { baseColor: "black"; emissiveFactor: Qt.vector3d(3.4, 1.5, 0.35) }
        }

        Node {                          // armillary rings, turning inside one another
            y: 1
            eulerRotation: Qt.vector3d(18, scene.time * 9, 0)
            Model {
                eulerRotation.x: 90
                geometry: mesh.torus(7.4, 0.22, 1.0, 128)
                materials: brass
            }
            Node {
                eulerRotation.x: scene.time * 14
                Model {
                    eulerRotation.z: 90
                    geometry: mesh.torus(6.4, 0.2, 0.8, 128)
                    materials: brass
                }
                Node {
                    eulerRotation.z: scene.time * 21
                    Model {
                        geometry: mesh.torus(5.4, 0.2, 0.6, 128)
                        materials: brass
                    }
                }
            }
        }

        Planet {
            brass: brass
            orbit: 11; size: 1.1; armHeight: -6.2; height: 0
            eulerRotation.y: 40 + scene.time * 24
            spin: scene.time * 50
            skin: "../assets/planet_rust.jpg"
        }
        Planet {
            brass: brass
            orbit: 16; size: 1.9; armHeight: -7.2; height: 1.5; tilt: 23
            eulerRotation.y: 160 + scene.time * 16
            spin: scene.time * 40
            skin: "../assets/planet_ocean.jpg"
            Node {                      // its moon
                eulerRotation.y: scene.time * 70
                Model {
                    source: "#Sphere"
                    x: 3.4
                    scale: Qt.vector3d(0.009, 0.009, 0.009)
                    materials: PrincipledMaterial { baseColorMap: Texture { source: "../assets/moon.jpg" } roughness: 0.6 }
                }
            }
        }
        Planet {
            brass: brass
            orbit: 22; size: 2.9; armHeight: -8.2; height: -0.5; tilt: 20
            eulerRotation.y: 265 + scene.time * 11
            spin: scene.time * 60
            skin: "../assets/planet_gas.jpg"
            Model {
                geometry: mesh.torus(4.9, 2.0, 0.06, 96)
                materials: PrincipledMaterial { baseColor: "#e3c79a"; metalness: 0.7; roughness: 0.3 }
            }
        }
        Planet {                        // this one swings out through the glass
            brass: brass
            orbit: 30; size: 2.0; armHeight: -9.2; height: 3; tilt: 60
            eulerRotation.y: 205 + scene.time * 8
            spin: scene.time * 30
            skin: "../assets/planet_ice.jpg"
        }
    }

    // ---- Dust, on both sides of the glass --------------------------------

    ParticleSystem3D {
        SpriteParticle3D {
            id: mote
            sprite: Texture { source: "../assets/dust.png" }
            maxAmount: 700
            color: "#a0ffd090"
            colorVariation: Qt.vector4d(0.1, 0.1, 0.2, 0.5)
            particleScale: 0.24
            blendMode: SpriteParticle3D.Screen
            billboard: true
            fadeInDuration: 2500
            fadeOutDuration: 2500
        }
        ParticleEmitter3D {
            particle: mote
            position: Qt.vector3d(0, 4, -45)
            shape: ParticleShape3D { type: ParticleShape3D.Cube; extents: Qt.vector3d(34, 24, 62) }
            emitRate: 45
            lifeSpan: 14000
            lifeSpanVariation: 3000
            particleScaleVariation: 0.12
            velocity: VectorDirection3D { direction: Qt.vector3d(0, 0.25, 0); directionVariation: Qt.vector3d(0.5, 0.4, 0.5) }
        }
        Wander3D {
            particles: [mote]
            globalAmount: Qt.vector3d(1.5, 1, 1.5)
            globalPace: Qt.vector3d(0.05, 0.05, 0.05)
            uniqueAmount: Qt.vector3d(1.5, 1.5, 1.5)
            uniquePace: Qt.vector3d(0.08, 0.08, 0.08)
        }
        Component.onCompleted: startTime = 14000
    }
}
