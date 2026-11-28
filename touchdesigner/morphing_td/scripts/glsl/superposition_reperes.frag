// superposition_reperes : écran technique du jalon J0 (projet morphing_td)
// Sortie 1280 x 720 : deux panneaux 640 x 640 (visage A à gauche, visage B à droite)
// au-dessus d'une bande de légende de 80 px.
// Entrées :
//   sTD2DInputs[0] = portrait A préparé (768², 8 bits)
//   sTD2DInputs[1] = portrait B préparé
//   sTD2DInputs[2] = repères (Chop to TOP, rgba32float, 514 x 2) : rangée 0 = A, rangée 1 = B,
//                    une colonne par point, r = x, g = y, b = k
// Repères en pixels de l'image 768, y vers le BAS (convention image) : t = 1 - y / 768.
// k : 0 repère (vert), 1 point clé (anneau magenta), 2 anneau de tête (jaune), 3 ovale (cyan), < 0 masqué.
uniform vec4 uStyle;   // x : rayon des points (px source), y : luminosité du fond (0..1)

out vec4 fragColor;

const float BANDE = 80.0;   // hauteur de la bande de légende, en px de sortie

vec3 couleur(float k)
{
	if (k > 2.5) return vec3(0.0, 0.9, 1.0);
	if (k > 1.5) return vec3(1.0, 0.85, 0.0);
	if (k > 0.5) return vec3(1.0, 0.1, 1.0);
	return vec3(0.15, 1.0, 0.15);
}

void main()
{
	vec2 sortie = vUV.st * uTDOutputInfo.res.zw;           // px de sortie, origine en bas à gauche
	float largeur = uTDOutputInfo.res.z * 0.5;              // 640
	float hauteur = uTDOutputInfo.res.w - BANDE;            // 640
	if (sortie.y < BANDE) {
		fragColor = TDOutputSwizzle(vec4(0.08, 0.08, 0.08, 1.0));
		return;
	}
	int face = sortie.x < largeur ? 0 : 1;
	vec2 uv = vec2(sortie.x - float(face) * largeur, sortie.y - BANDE) / vec2(largeur, hauteur);
	vec4 cA = texture(sTD2DInputs[0], uv);
	vec4 cB = texture(sTD2DInputs[1], uv);
	vec3 col = (face == 0 ? cA.rgb : cB.rgb) * uStyle.y;

	vec2 source = uTD2DInfos[0].res.zw;                     // 768 x 768
	vec2 p = vec2(uv.x * source.x, (1.0 - uv.y) * source.y); // px source, y vers le bas
	float aa = source.x / largeur;                          // 1 px de sortie en px source
	float r = max(uStyle.x, 0.5);
	int n = int(uTD2DInfos[2].res.z);
	for (int i = 0; i < n; i++) {
		vec4 v = texelFetch(sTD2DInputs[2], ivec2(i, face), 0);
		float k = v.b;
		if (k < -0.5) continue;
		float d = length(p - v.rg);
		float couverture;
		if (k > 0.5 && k < 1.5) {
			couverture = clamp(0.5 + (0.6 * aa - abs(d - 2.6 * r)) / aa, 0.0, 1.0);
		} else {
			float rr = k > 1.5 ? (k > 2.5 ? 1.7 * r : 1.8 * r) : r;
			couverture = clamp(0.5 + (rr - d) / aa, 0.0, 1.0);
		}
		col = mix(col, couleur(k), couverture);
	}
	fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
