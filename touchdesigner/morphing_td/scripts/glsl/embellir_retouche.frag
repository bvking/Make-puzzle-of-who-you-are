// embellir_retouche.frag — retouche R2 « sûr » (spec annexe E.4), en Lab flottant, seulement dans
// les masques. Seuils exprimés dans le Lab 8 bits d'OpenCV (L × 2,55 ; a, b + 128), comme la recette.
//  Peau : bande = g1 − g2 (σ1 = 1,1 k, σ2 = 5,5 k) avec « coring » exp(−(|bande_L|/τ)²) qui garde
//         montures, mèches et piercings, puis seuillage doux au plancher (pores sous le plancher
//         intacts) ; sortie = Lab − g_peau · bande · coring · masque.
//  Teint : (g2 − g3) réduit de g_teint (pondération L 0,5 ; a 1 ; b 1), coring à 2,5 τ, plancher × 0,7.
//         Garde-fou : la chroma C* d'un pixel ne baisse jamais de plus de uSeuils.z (× masque).
//  Yeux : sclère L + 4 g sur les pixels déjà clairs, rougeur a* × (1 − 0,35 g), iris : contraste
//         local + 12 % g autour de la moyenne de l'iris. Rien sur un œil fermé (masques à 0).
// La sortie est l'image d'entrée + (Lab→RGB(retouché) − Lab→RGB(Lab)) : hors des masques, le pixel
// est recopié tel quel (exact). Sortie rgba16float, lue par la passe de déformation.
// Entrées : 0 image (8 bits), 1 Lab, 2 g2, 3 g3 (résolution réduite, lus en bilinéaire),
// 4 masques, 5 sommes partielles des iris (2 × 64).
uniform samplerBuffer uPts;
uniform vec4 uGains;    // x : peau, y : teint, z : yeux, w : visage présent et s > 0
uniform vec4 uSeuils;   // x : plancher (Lab 8 bits), y : τ du coring (L 8 bits), z : baisse max de C*, w : σ1 (px)
layout(location = 0) out vec4 fragColor;

vec2 P(int i) { return texelFetch(uPts, i).xy; }

float lin(float c) { return c <= 0.04045 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4); }
float srgb(float c) { c = max(c, 0.0); return c <= 0.0031308 ? 12.92 * c : 1.055 * pow(c, 1.0 / 2.4) - 0.055; }

vec3 lab2rgb(vec3 lab)
{
	float fy = (lab.x + 16.0) / 116.0;
	vec3 f = vec3(fy + lab.y / 500.0, fy, fy - lab.z / 200.0);
	vec3 xyz = mix((f - 16.0 / 116.0) / 7.787, f * f * f, step(vec3(0.206893), f));
	xyz.y = lab.x > 7.9996 ? fy * fy * fy : lab.x / 903.3;
	xyz *= vec3(0.950456, 1.0, 1.088754);
	const mat3 Mi = mat3(3.240479, -0.969256, 0.055648,
	                     -1.537150, 1.875991, -0.204043,
	                     -0.498535, 0.041556, 1.057311);
	vec3 l = Mi * xyz;
	return vec3(srgb(l.r), srgb(l.g), srgb(l.b));
}

int reflete(int i, int n)
{
	if (i < 0) i = -i;
	if (i >= n) i = 2 * n - 2 - i;
	return clamp(i, 0, n - 1);
}

void main()
{
	ivec2 q = ivec2(gl_FragCoord.xy);
	vec4 src = texelFetch(sTD2DInputs[0], q, 0);
	vec4 m = texelFetch(sTD2DInputs[4], q, 0);
	float mp = m.r >= 1e-4 ? m.r : 0.0;
	float ms = m.g >= 1e-4 ? m.g : 0.0;
	float mi = m.b >= 1e-4 ? m.b : 0.0;
	if (uGains.w < 0.5 || (mp == 0.0 && ms == 0.0 && mi == 0.0)) {
		fragColor = TDOutputSwizzle(src);
		return;
	}
	vec3 lab = texelFetch(sTD2DInputs[1], q, 0).rgb;
	const vec3 U8 = vec3(2.55, 1.0, 1.0);
	vec3 o8 = lab * U8;
	float plancher = uSeuils.x;
	float tau = max(uSeuils.y, 1e-3);
	if (mp > 0.0 && (uGains.x > 0.0 || uGains.y > 0.0)) {
		// g1 : flou gaussien σ1 (≈ 1,2 px) en 2D, rayon 3 σ1 (au plus 6), poids séparables précalculés
		float s1 = max(uSeuils.w, 0.3);
		int R1 = min(int(ceil(3.0 * s1)), 6);
		float k1 = -0.5 / (s1 * s1);
		float wk[13];
		for (int i = 0; i <= 2 * R1; i++)
			wk[i] = exp(k1 * float((i - R1) * (i - R1)));
		ivec2 n = ivec2(uTD2DInfos[1].res.zw);
		vec3 g1 = vec3(0.0);
		float ws = 0.0;
		for (int dy = -R1; dy <= R1; dy++) {
			int y = reflete(q.y + dy, n.y);
			for (int dx = -R1; dx <= R1; dx++) {
				float w = wk[dx + R1] * wk[dy + R1];
				g1 += w * texelFetch(sTD2DInputs[1], ivec2(reflete(q.x + dx, n.x), y), 0).rgb;
				ws += w;
			}
		}
		g1 /= ws;
		// g2, g3 : calculés à résolution réduite (flou_h / flou_v), relus en bilinéaire
		vec2 uv = gl_FragCoord.xy * uTD2DInfos[0].res.xy;
		vec3 g2 = texture(sTD2DInputs[2], uv).rgb;
		vec3 g3 = texture(sTD2DInputs[3], uv).rgb;
		vec3 bande = (g1 - g2) * U8;
		float coeur = exp(-pow(abs(bande.x) / tau, 2.0));
		bande = sign(bande) * max(abs(bande) - plancher, 0.0);
		vec3 teint = (g2 - g3) * U8;
		float tcoeur = exp(-pow(abs(teint.x) / (2.5 * tau), 2.0));
		teint = sign(teint) * max(abs(teint) - 0.7 * plancher, 0.0);
		o8 -= uGains.x * bande * coeur * mp;
		o8 -= uGains.y * teint * tcoeur * mp * vec3(0.5, 1.0, 1.0);
		float c0 = length(lab.yz);
		float c1 = length(o8.yz);
		float cmin = c0 - uSeuils.z * mp;
		if (c1 < cmin && c1 > 1e-6)
			o8.yz *= cmin / c1;
	}
	if ((ms > 0.0 || mi > 0.0) && uGains.z > 0.0) {
		float g = uGains.z;
		float clair = clamp((o8.x - 110.0) / 40.0, 0.0, 1.0);
		float w = ms * clair * g;
		o8.x += 4.0 * w;
		o8.y *= 1.0 - 0.35 * w;
		if (mi > 0.0) {
			vec2 p = gl_FragCoord.xy;
			int k = (distance(p, P(468)) <= distance(p, P(473))) ? 0 : 1;
			vec2 somme = vec2(0.0);
			int nb = int(uTD2DInfos[5].res.w);
			for (int j = 0; j < nb; j++)
				somme += texelFetch(sTD2DInputs[5], ivec2(k, j), 0).rg;
			if (somme.y > 4.0)
				o8.x += (o8.x - somme.x / somme.y * 2.55) * 0.12 * g * mi;
		}
	}
	o8.x = clamp(o8.x, 0.0, 255.0);
	vec3 rgb = src.rgb + (lab2rgb(o8 / U8) - lab2rgb(lab));
	fragColor = TDOutputSwizzle(vec4(clamp(rgb, 0.0, 1.0), src.a));
}
