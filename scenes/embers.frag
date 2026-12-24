// Charred wood and coals. The mesh's UVs hold how deep into a crack each
// point is, and how hot that part burns.
float slowNoise(vec2 p)
{
    return texture(noiseMap, p / 256.0).r;
}

void MAIN()
{
    vec3 p = VAR_WORLD_POSITION;
    float crack = UV0.x;
    float heat = UV0.y;

    // Waves of heat wander over the surface as air reaches it
    float wave = slowNoise(p.xz * 0.35 + vec2(time * 0.35, p.y * 0.3))
               * 0.6 + slowNoise(p.zx * 0.9 + vec2(p.y * 0.8, -time * 0.8)) * 0.4;
    float glow = heat * (0.35 + 1.3 * wave);
    float grain = slowNoise(p.xy * 5.0 + p.z * 3.0);

    float ash = smoothstep(0.35, 0.95, VAR_WORLD_NORMAL.y) * (0.35 + 0.65 * grain) * ashiness;
    BASE_COLOR = vec4(mix(vec3(0.022, 0.017, 0.014) * (0.6 + grain), vec3(0.26, 0.24, 0.22), ash * (1.0 - crack)), 1.0);
    ROUGHNESS = 0.9;
    METALNESS = 0.0;
    SPECULAR_AMOUNT = 0.2;

    float hot = clamp(crack * glow * 1.7 + (glow - 0.85) * 0.6, 0.0, 1.5);
    vec3 colour = mix(vec3(1.0, 0.045, 0.004), vec3(1.0, 0.34, 0.05), smoothstep(0.3, 1.1, hot));
    EMISSIVE_COLOR = colour * hot * hot * 1.9 * strength;
}
