// fran_ajout.frag — rajeunissement avancé FRAN en direct (jalon J8) : image courante + Δ transporté.
// sortie = clamp(entrée + actif · Δ · (1 − bouche), 0, 1), en flottant 32 bits (lue par la retouche R2).
// « bouche » : intérieur des lèvres sur les repères COURANTS (la bouche peut s'ouvrir après l'image
// figée : FRAN blanchit et régularise les dents), polygone 78…95, dilaté et adouci comme le masque du
// worker : Φ((distance signée + dilatation) / σ), dilatation 0,025 et σ 0,012 × distance inter-iris.
// Hors du maillage, Δ = 0 : le pixel est l'entrée (exacte au bit près en 8 bits).
// Entrées : 0 entrée calée (8 bits), 1 Δ transporté (rgba32float, rendu_delta).
// Uniformes : uPts (texture buffer 478 × (x, y px y vers le HAUT, z)), uAjout (x : actif, y : dilatation
// px, z : σ px).
uniform samplerBuffer uPts;
uniform vec4 uAjout;
layout(location = 0) out vec4 fragColor;

const int BOUCHE[20] = int[20](78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308, 324, 318, 402, 317, 14, 87, 178, 88, 95);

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

float sdBouche(vec2 p)   // distance signée au polygone de la bouche, positive à l'intérieur
{
	vec2 vj = P(BOUCHE[19]);
	float dmin = 1e20;
	bool dedans = false;
	for (int i = 0; i < 20; i++) {
		vec2 vi = P(BOUCHE[i]);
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
	ivec2 q = ivec2(gl_FragCoord.xy);
	vec4 src = texelFetch(sTD2DInputs[0], q, 0);
	if (uAjout.x < 0.5) {
		fragColor = TDOutputSwizzle(src);
		return;
	}
	vec3 d = texelFetch(sTD2DInputs[1], q, 0).rgb;
	if (d == vec3(0.0)) {
		fragColor = TDOutputSwizzle(src);
		return;
	}
	float bouche = Phi((sdBouche(gl_FragCoord.xy) + uAjout.y) / max(uAjout.z, 0.5));
	fragColor = TDOutputSwizzle(vec4(clamp(src.rgb + d * (1.0 - bouche), 0.0, 1.0), src.a));
}
