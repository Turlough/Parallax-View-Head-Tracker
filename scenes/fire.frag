// Volumetric flames. Each pixel steps through a box of space, adding up the
// light given off by a turbulent, rising field, so it is right from any angle.
VARYING vec3 worldPos;

const int STEPS = 40;

// Smooth 3D noise from one lookup: green holds the same noise as red, shifted
// by (37, 17), so neighbouring layers can be blended together.
float noise3(vec3 p)
{
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    vec2 uv = i.xy + vec2(37.0, 17.0) * i.z + f.xy;
    vec2 rg = textureLod(noiseMap, (uv + 0.5) / 256.0, 0.0).yx;
    return mix(rg.x, rg.y, f.z);
}

// How hot it is at p: above 0 is flame.
float heatAt(vec3 p)
{
    float h = (p.y - base) / tall;                      // 0 at the logs, 1 at the tips
    vec2 r = vec2(p.x / spread.x, (p.z - middle) / spread.y);
    float sway = clamp(h, 0.0, 1.0);                    // more the higher it gets
    float body = 1.0 - dot(r, r) * (0.75 + 0.9 * sway);
    // Skip the noise wherever even the strongest could not make a flame
    if (0.53 + body * 0.62 - max(h, 0.0) * 0.49 < 0.0 || h < -0.10)
        return 0.0;

    vec3 q = p * vec3(0.17, 0.085, 0.17);
    q.y -= time * 1.15;

    q.x += (noise3(vec3(p.x * 0.05, p.y * 0.06 - time * 0.55, p.z * 0.05 + 9.0)) - 0.5) * 3.2 * sway;
    q.z += (noise3(vec3(p.z * 0.05 + 31.0, p.y * 0.06 - time * 0.5, p.x * 0.05)) - 0.5) * 2.0 * sway;

    float n = noise3(q) * 0.56
            + noise3(q * 2.1 + vec3(0.0, -time * 0.6, 7.0)) * 0.28
            + noise3(q * 4.3 + vec3(3.0, -time * 1.3, 0.0)) * 0.16;

    // Separate tongues, which come and go along the logs
    float tongue = noise3(vec3(p.x * 0.13, time * 0.35, p.z * 0.11 + 50.0));
    float reach = 0.42 + 0.85 * tongue;

    float foot = smoothstep(-0.10, 0.06, h);
    return (n * 1.25 + body * 0.62 - 0.72 - max(h, 0.0) / reach * 0.62) * foot;
}

void MAIN()
{
    vec3 dir = normalize(worldPos - CAMERA_POSITION);
    vec3 a = (boxMin - CAMERA_POSITION) / dir;
    vec3 b = (boxMax - CAMERA_POSITION) / dir;
    vec3 lo = min(a, b);
    vec3 hi = max(a, b);
    float start = max(max(lo.x, lo.y), max(lo.z, 0.0));
    float end = min(hi.x, min(hi.y, hi.z));

    // Stop at whatever solid thing is in the way. The camera always faces -z.
    float depth = texelFetch(DEPTH_TEXTURE, ivec2(gl_FragCoord.xy), 0).r;
    float near = CAMERA_PROPERTIES.x;
    float far = CAMERA_PROPERTIES.y;
    end = min(end, near * far / (far - depth * (far - near)) / -dir.z);

    vec3 light = vec3(0.0);
    float through = 1.0;
    if (end > start) {
        float dt = (end - start) / float(STEPS);
        // Start each pixel at a different offset, which hides the steps
        float jitter = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + time * 7.0);
        float t = start + dt * jitter;
        for (int i = 0; i < STEPS && through > 0.03; ++i) {
            vec3 p = CAMERA_POSITION + dir * t;
            float heat = heatAt(p);
            if (heat > 0.0) {
                float core = clamp(heat * 2.7, 0.0, 1.0);
                vec3 colour = mix(vec3(1.0, 0.075, 0.004), vec3(1.0, 0.20, 0.014), smoothstep(0.0, 0.45, core));
                colour = mix(colour, vec3(1.0, 0.42, 0.065), smoothstep(0.5, 1.0, core));
                // A hint of blue where the gas first catches
                float root = (1.0 - smoothstep(0.0, 0.16, (p.y - base) / tall)) * (1.0 - core);
                colour = mix(colour, vec3(0.10, 0.22, 1.0), root * 0.3);
                float amount = smoothstep(0.0, 0.30, heat) * dt;
                light += through * colour * amount * (0.05 + 0.30 * core * core) * strength;
                through *= exp(-amount * 0.13);
            }
            t += dt;
        }
    }
    FRAGCOLOR = vec4(light, 1.0 - through);
}
