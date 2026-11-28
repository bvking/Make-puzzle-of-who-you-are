// embellir_iris.frag — luminance moyenne de chaque iris (contraste local de l'iris, recette R2).
// Réduction parallèle : sortie 2 × 64 rgba32float ; la colonne k = œil (0 : image gauche, iris 468 ;
// 1 : image droite, iris 473) ; la rangée j somme les rangées j, j + 64, j + 128… de la boîte de
// l'iris : r = Σ poids·L*, g = Σ poids (poids = masque d'iris, déjà nul pour un œil fermé).
// La retouche additionne les 64 sommes partielles de l'œil le plus proche.
// Entrées : 0 = Lab (32 f), 1 = masques (B = iris).
uniform samplerBuffer uPts;
uniform vec4 uYeux;    // x, y : portes des yeux, z : W (px), w : visage présent
layout(location = 0) out vec4 fragColor;

vec2 P(int i) { return texelFetch(uPts, i).xy; }

void main()
{
	int k = int(gl_FragCoord.x);
	int rang = int(gl_FragCoord.y);
	int nb = int(uTDOutputInfo.res.w);
	float porte = (k == 0) ? uYeux.x : uYeux.y;
	if (uYeux.w < 0.5 || porte <= 0.0) {
		fragColor = TDOutputSwizzle(vec4(0.0, 0.0, 0.0, 1.0));
		return;
	}
	int c0 = (k == 0) ? 468 : 473;
	vec2 c = P(c0);
	float r = 0.0;
	for (int j = 1; j <= 4; j++)
		r += length(P(c0 + j) - c);
	r *= 0.25;
	float R = 1.05 * r + 3.0 * (0.003 * uYeux.z + 0.5) + 2.0;
	ivec2 n = ivec2(uTD2DInfos[0].res.zw) - 1;
	ivec2 lo = clamp(ivec2(floor(c - R)), ivec2(0), n);
	ivec2 hi = clamp(ivec2(ceil(c + R)), ivec2(0), n);
	float sw = 0.0;
	float sl = 0.0;
	for (int y = lo.y + rang; y <= hi.y; y += nb) {
		for (int x = lo.x; x <= hi.x; x++) {
			float w = texelFetch(sTD2DInputs[1], ivec2(x, y), 0).b;
			sl += w * texelFetch(sTD2DInputs[0], ivec2(x, y), 0).r;
			sw += w;
		}
	}
	fragColor = TDOutputSwizzle(vec4(sl, sw, 0.0, 1.0));
}
