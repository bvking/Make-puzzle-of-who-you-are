// embellir_deformation.frag — légère « détente » par un champ de déplacement guidé par les repères :
// somme de 6 bosses gaussiennes (commissures, pommettes, têtes de sourcils en option), calculées par
// Mode2Ext à partir des repères de l'image affichée :
//   d(p) = Σ v·exp(−a²/2σa² − l²/2σl²), a = (p − c)·haut, l = composante latérale,
//   σa = σ vers le haut si a > 0, sinon σ vers le bas (pommettes : portée courte vers le haut, pour
//   ne toucher ni la paupière inférieure ni le bas d'une monture de lunettes) ; σl = σ latéral, ou,
//   du côté opposé à la poussée latérale de la bosse, σ latéral intérieur s'il est donné (.w, J8 :
//   les commissures ne soulèvent plus le centre de la bouche ; même règle que embellir_direct.champ).
// Le déplacement s'éteint au bord du visage : × Φ((distance signée à l'ovale − 0,04 W) / 0,015 W) ;
// la silhouette et le fond restent exacts.
// Échantillonnage inverse au premier ordre, comme la recette : sortie(p) = retouche(p − d(p)), avec un
// noyau de Lanczos-3 (6 × 6) qui garde mieux le grain de la peau qu'une interpolation bicubique.
// AUCUN agrandissement des yeux, AUCUN amincissement de la mâchoire : aucune bosse sur les yeux ni sur
// la mâchoire. Là où |d| < seuil, le pixel est recopié tel quel (image exacte hors du visage).
// Entrée 0 : retouche (rgba16float). Sortie rgba8fixed.
uniform samplerBuffer uPts;
uniform vec4 uBosses[12];   // [2i] = (cx, cy, vx, vy), [2i + 1] = (σ latéral, σ haut, σ bas, σ latéral intérieur ou 0) ; px, y vers le haut
uniform vec4 uDeform;       // x : actif, y : seuil (px)
uniform vec4 uAxe;          // xy : axe « haut » du visage (unitaire, y vers le haut), z : W (px)
layout(location = 0) out vec4 fragColor;

const int OVAL[36] = int[36](10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378,
	400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109);

vec2 P(int i) { return texelFetch(uPts, i).xy; }

float erfA(float x)
{
	float s = sign(x);
	x = abs(x);
	float t = 1.0 / (1.0 + 0.3275911 * x);
	float y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * exp(-x * x);
	return s * y;
}

float Phi(float x) { return 0.5 * (1.0 + erfA(x * 0.70710678)); }

float sdOvale(vec2 p)
{
	vec2 vj = P(OVAL[35]);
	float dmin = 1e20;
	bool dedans = false;
	for (int i = 0; i < 36; i++) {
		vec2 vi = P(OVAL[i]);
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

float lanczos3(float x)
{
	x = abs(x);
	if (x < 1e-5)
		return 1.0;
	if (x >= 3.0)
		return 0.0;
	float px = 3.14159265 * x;
	return 3.0 * sin(px) * sin(px / 3.0) / (px * px);
}

vec4 echantillon(vec2 x)   // x en pixels : le centre du pixel i est en i + 0,5
{
	vec2 f = x - 0.5;
	vec2 i0 = floor(f);
	vec2 t = f - i0;
	ivec2 n = ivec2(uTD2DInfos[0].res.zw) - 1;
	float wx[6];
	float wy[6];
	float sx = 0.0;
	float sy = 0.0;
	for (int k = 0; k < 6; k++) {
		wx[k] = lanczos3(t.x - float(k - 2));
		wy[k] = lanczos3(t.y - float(k - 2));
		sx += wx[k];
		sy += wy[k];
	}
	vec4 acc = vec4(0.0);
	for (int j = 0; j < 6; j++) {
		int y = clamp(int(i0.y) - 2 + j, 0, n.y);
		for (int i = 0; i < 6; i++) {
			int xx = clamp(int(i0.x) - 2 + i, 0, n.x);
			acc += wx[i] * wy[j] * texelFetch(sTD2DInputs[0], ivec2(xx, y), 0);
		}
	}
	return acc / (sx * sy);
}

void main()
{
	vec2 p = gl_FragCoord.xy;
	ivec2 q = ivec2(p);
	vec2 d = vec2(0.0);
	if (uDeform.x > 0.5) {
		vec2 h = uAxe.xy;
		vec2 l = vec2(-h.y, h.x);
		for (int i = 0; i < 6; i++) {
			vec4 s = uBosses[2 * i + 1];
			if (s.x <= 0.0)
				continue;
			vec2 e = p - uBosses[2 * i].xy;
			float a = dot(e, h);
			float b = dot(e, l);
			float sa = a > 0.0 ? s.y : s.z;
			float sl = (s.w > 0.0 && b * dot(uBosses[2 * i].zw, l) < 0.0) ? s.w : s.x;
			d += uBosses[2 * i].zw * exp(-a * a / (2.0 * sa * sa) - b * b / (2.0 * sl * sl));
		}
	}
	if (length(d) >= uDeform.y)
		d *= Phi((sdOvale(p) - 0.04 * uAxe.z) / (0.015 * uAxe.z));
	if (length(d) < uDeform.y) {
		fragColor = TDOutputSwizzle(texelFetch(sTD2DInputs[0], q, 0));
		return;
	}
	vec4 c = echantillon(p - d);
	fragColor = TDOutputSwizzle(vec4(clamp(c.rgb, 0.0, 1.0), 1.0));
}
