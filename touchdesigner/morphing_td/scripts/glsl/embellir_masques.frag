// embellir_masques.frag — masques du mode 2 (R2 « sûr »), calculés à chaque image à partir des
// 478 repères du direct (texture buffer uPts : x, y en pixels de l'image 768, y vers le HAUT).
// Les masques de la recette (embellir.py) sont des polygones remplis, érodés ou dilatés, puis
// adoucis par un flou gaussien. Ici : distance signée exacte aux contours (positive dedans), puis
// Φ(distance / σ) = flou gaussien d'un bord droit. Aucun repère n'est écrit ailleurs qu'en mémoire GPU.
// Sortie rgba16float :
//   R = peau : ovale érodé de 0,015 W, moins yeux, sourcils, lèvres et narines dilatés de 0,025 W,
//       σ = 0,02 W ;
//   G = blanc de l'œil : œil érodé de 0,004 W hors du disque d'iris (rayon × 1,05), σ = 0,004 W + 0,5 ;
//   B = iris : disque × 1,05 dans l'œil érodé, σ = 0,003 W + 0,5 ;
//   G et B sont multipliés par la porte de chaque œil (0 si l'œil est fermé).
uniform samplerBuffer uPts;
uniform vec4 uYeux;    // x : porte œil image gauche (iris 468), y : porte œil image droite (473), z : W (px), w : visage présent
uniform vec4 uBoite;   // zone utile (px, y vers le haut) : xmin, ymin, xmax, ymax
layout(location = 0) out vec4 fragColor;

const int IDX[121] = int[121](
	10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109,
	33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246,
	263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466,
	46, 53, 52, 65, 55, 107, 66, 105, 63, 70,
	276, 283, 282, 295, 285, 336, 296, 334, 293, 300,
	61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185,
	98, 64, 240, 75, 79, 2, 309, 305, 460, 294, 327, 326, 97);
// 0 ovale, 1 œil image gauche, 2 œil image droite, 3 et 4 sourcils, 5 lèvres, 6 narines
const int DEBUT[7] = int[7](0, 36, 52, 68, 78, 88, 108);
const int NB[7] = int[7](36, 16, 16, 10, 10, 20, 13);

vec2 P(int i) { return texelFetch(uPts, i).xy; }

float erfA(float x)    // Abramowitz et Stegun 7.1.26 (erreur < 1,5e-7)
{
	float s = sign(x);
	x = abs(x);
	float t = 1.0 / (1.0 + 0.3275911 * x);
	float y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * exp(-x * x);
	return s * y;
}

float Phi(float x) { return 0.5 * (1.0 + erfA(x * 0.70710678)); }

float sdPoly(int k, vec2 p)   // distance signée au polygone k, positive à l'intérieur (pair-impair)
{
	int d0 = DEBUT[k];
	int n = NB[k];
	vec2 vj = P(IDX[d0 + n - 1]);
	float dmin = 1e20;
	bool dedans = false;
	for (int i = 0; i < n; i++) {
		vec2 vi = P(IDX[d0 + i]);
		vec2 e = vj - vi;
		vec2 w = p - vi;
		vec2 b = w - e * clamp(dot(w, e) / max(dot(e, e), 1e-12), 0.0, 1.0);
		dmin = min(dmin, dot(b, b));
		if ((vi.y > p.y) != (vj.y > p.y) && p.x < (vj.x - vi.x) * (p.y - vi.y) / (vj.y - vi.y) + vi.x)
			dedans = !dedans;
		vj = vi;
	}
	return (dedans ? 1.0 : -1.0) * sqrt(dmin);
}

void main()
{
	vec2 p = gl_FragCoord.xy;
	if (uYeux.w < 0.5 || p.x < uBoite.x || p.y < uBoite.y || p.x > uBoite.z || p.y > uBoite.w) {
		fragColor = TDOutputSwizzle(vec4(0.0, 0.0, 0.0, 1.0));
		return;
	}
	float W = uYeux.z;
	// peau
	float eo = max(1.0, floor(0.015 * W));
	float rt = 0.025 * W;
	float sd = sdPoly(0, p) - eo;
	float dYeux[2];
	for (int k = 1; k < 7; k++) {
		float d = sdPoly(k, p);
		if (k <= 2)
			dYeux[k - 1] = d;
		sd = min(sd, -d - rt);
	}
	float peau = Phi(sd / (0.02 * W));
	// yeux
	float ee = max(1.0, floor(0.004 * W));
	float ss = 0.004 * W + 0.5;
	float si = 0.003 * W + 0.5;
	float scl = 0.0;
	float iri = 0.0;
	for (int k = 0; k < 2; k++) {
		float porte = (k == 0) ? uYeux.x : uYeux.y;
		if (porte <= 0.0)
			continue;
		int c0 = (k == 0) ? 468 : 473;
		vec2 c = P(c0);
		float r = 0.0;
		for (int j = 1; j <= 4; j++)
			r += length(P(c0 + j) - c);
		float R = 1.05 * 0.25 * r;
		float de = dYeux[k] - ee;
		float dc = length(p - c);
		scl += porte * Phi(min(de, dc - R) / ss);
		iri += porte * Phi(min(de, R - dc) / si);
	}
	fragColor = TDOutputSwizzle(vec4(peau, scl, iri, 1.0));
}
