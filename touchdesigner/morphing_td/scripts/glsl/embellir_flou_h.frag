// embellir_flou_h.frag — passe HORIZONTALE du flou gaussien du Lab, deux σ à la fois
// (g2 : σ2 = 5,5 k ; g3 : σ3 = 22 k ; k = W / 400), calculée sur le Lab RÉDUIT (lab_reduit, 1/R de
// la résolution) : σ, rayon et boîte sont donnés en pixels réduits. Noyau de rayon 4 σ normalisé et bord
// « reflect 101 », comme cv2.GaussianBlur sur des flottants. Calcul limité à la zone utile :
// la boîte du visage, élargie en hauteur du rayon de la passe verticale (qui lit ±R3 rangées).
// Sorties rgba16float (filtrables) : couleur 0 = g2 horizontal, couleur 1 = g3 horizontal (Render Select TOP).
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
	float s2 = max(uFlou.x, 0.3);
	float s3 = max(uFlou.y, 0.3);
	int R2 = int(min(ceil(4.0 * s2), uFlou.z));
	int R3 = int(min(ceil(4.0 * s3), uFlou.z));
	if (uFlou.w < 0.5 || p.x < uBoite.x || p.x > uBoite.z
			|| p.y < uBoite.y - float(R3) - 1.0 || p.y > uBoite.w + float(R3) + 1.0) {
		o2 = TDOutputSwizzle(vec4(0.0));
		o3 = TDOutputSwizzle(vec4(0.0));
		return;
	}
	int n = int(uTD2DInfos[0].res.z);
	float k2 = -0.5 / (s2 * s2);
	float k3 = -0.5 / (s3 * s3);
	vec3 a2 = vec3(0.0);
	vec3 a3 = vec3(0.0);
	float w2s = 0.0;
	float w3s = 0.0;
	for (int i = -R3; i <= R3; i++) {
		vec3 v = texelFetch(sTD2DInputs[0], ivec2(reflete(q.x + i, n), q.y), 0).rgb;
		float fi = float(i * i);
		float w3 = exp(k3 * fi);
		a3 += w3 * v;
		w3s += w3;
		if (abs(i) <= R2) {
			float w2 = exp(k2 * fi);
			a2 += w2 * v;
			w2s += w2;
		}
	}
	o2 = TDOutputSwizzle(vec4(a2 / w2s, 1.0));
	o3 = TDOutputSwizzle(vec4(a3 / w3s, 1.0));
}
