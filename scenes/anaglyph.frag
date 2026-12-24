// Combines both eyes' views for 3D glasses, with the same sums as glasses.py:
// the screen shows  redLight * R + cyanLight * C,  and whatever each lens lets
// through of the wrong colour is taken back out of the other picture.
float grey(vec3 c)
{
    float v = clamp(dot(max(c, 0.0), vec3(0.299, 0.587, 0.114)), 0.0, 1.0);
    if (light < 0.5)
        return v;
    // Dark on light. Spacing the greys as the eye does keeps faint lines visible.
    float ink = 1.0 - 0.94 * pow(v, 1.0 / 2.2);
    return pow(ink, 2.2);
}

void MAIN()
{
    float redView = grey(texture(otherEye, INPUT_UV).rgb);
    float cyanView = grey(texture(INPUT, INPUT_UV).rgb);
    float c = (1.0 - redLeak) * cyanView + redLeak * (1.0 - redView);
    float r = (1.0 - cyanLeak) * redView + cyanLeak * (1.0 - cyanView);
    vec3 shown = min(redLight * r + cyanLight * c, vec3(1.0));
    FRAGCOLOR = vec4(pow(shown, vec3(1.0 / 2.2)), 1.0);
}
