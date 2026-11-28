// embellir_lab.frag — image 8 bits (sRGB, Pass-Through) → CIE L*a*b* D65 en flottant, comme
// cv2.cvtColor(..., COLOR_RGB2Lab) sur des flottants (L dans [0, 100], a et b autour de 0).
// Sortie rgba32float : (L*, a*, b*, 1). Calculs Lab en flottant, jamais en 8 bits (vérification).
layout(location = 0) out vec4 fragColor;

float lin(float c) { return c <= 0.04045 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4); }

vec3 rgb2lab(vec3 c)
{
	vec3 l = vec3(lin(c.r), lin(c.g), lin(c.b));
	const mat3 M = mat3(0.412453, 0.212671, 0.019334,
	                    0.357580, 0.715160, 0.119193,
	                    0.180423, 0.072169, 0.950227);
	vec3 xyz = (M * l) / vec3(0.950456, 1.0, 1.088754);
	vec3 f = mix(7.787 * xyz + 16.0 / 116.0, pow(max(xyz, vec3(0.0)), vec3(1.0 / 3.0)), step(vec3(0.008856), xyz));
	float L = xyz.y > 0.008856 ? 116.0 * f.y - 16.0 : 903.3 * xyz.y;
	return vec3(L, 500.0 * (f.x - f.y), 200.0 * (f.y - f.z));
}

void main()
{
	vec4 c = texelFetch(sTD2DInputs[0], ivec2(gl_FragCoord.xy), 0);
	fragColor = TDOutputSwizzle(vec4(rgb2lab(c.rgb), 1.0));
}
