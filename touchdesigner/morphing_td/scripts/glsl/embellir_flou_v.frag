// embellir_flou_v.frag — passe VERTICALE du flou gaussien du Lab (suite de embellir_flou_h).
// Entrée 0 : g2 horizontal (σ2), entrée 1 : g3 horizontal (σ3). Même noyau, même bord.
// Résolution réduite (1/R) ; σ, rayon et boîte en pixels réduits.
// Sorties rgba16float : couleur 0 = g2 = flou σ2 du Lab, couleur 1 = g3 = flou σ3 du Lab ; la retouche
// les relit en bilinéaire à pleine résolution.
uniform vec4 uFlou;    // x : σ2, y : σ3 (px), z : rayon maximal (px), w : visage présent
uniform vec4 uBoite;   // zone utile (px, y vers le haut) : xmin, ymin, xmax, ymax
layout(location = 0) out vec4 o2;
layout(location = 1) out vec4 o3;

int reflete(int i, int n)
{
	if (i < 0) i = -i;
	if (i >= n) i = 2 * n - 2 - i;
	return clamp(i, 0, n - 1);
}

void main()
{
	vec2 p = gl_FragCoord.xy;
	ivec2 q = ivec2(p);
	if (uFlou.w < 0.5 || p.x < uBoite.x || p.x > uBoite.z || p.y < uBoite.y || p.y > uBoite.w) {
		o2 = TDOutputSwizzle(vec4(0.0));
		o3 = TDOutputSwizzle(vec4(0.0));
		return;
	}
	float s2 = max(uFlou.x, 0.3);
	float s3 = max(uFlou.y, 0.3);
	int R2 = int(min(ceil(4.0 * s2), uFlou.z));
	int R3 = int(min(ceil(4.0 * s3), uFlou.z));
	int n = int(uTD2DInfos[0].res.w);
	float k2 = -0.5 / (s2 * s2);
	float k3 = -0.5 / (s3 * s3);
	vec3 a2 = vec3(0.0);
	vec3 a3 = vec3(0.0);
	float w2s = 0.0;
	float w3s = 0.0;
	for (int i = -R3; i <= R3; i++) {
		int y = reflete(q.y + i, n);
		float fi = float(i * i);
		float w3 = exp(k3 * fi);
		a3 += w3 * texelFetch(sTD2DInputs[1], ivec2(q.x, y), 0).rgb;
		w3s += w3;
		if (abs(i) <= R2) {
			float w2 = exp(k2 * fi);
			a2 += w2 * texelFetch(sTD2DInputs[0], ivec2(q.x, y), 0).rgb;
			w2s += w2;
		}
	}
	o2 = TDOutputSwizzle(vec4(a2 / w2s, 1.0));
	o3 = TDOutputSwizzle(vec4(a3 / w3s, 1.0));
}
