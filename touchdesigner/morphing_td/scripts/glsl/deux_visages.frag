// deux_visages.frag — source TEST « Deux visages (test) » du COMP capture (jalon J8).
// Entrée 0 : p03 open-laugh, entrée 1 : p05 closed-eyes (portraits publics préparés, 768²).
// Chaque portrait est réduit de moitié par la moyenne EXACTE de 2 × 2 pixels et posé sur blanc :
// p03 à gauche (x 0–384), p05 à droite (x 384–768), centrés en hauteur (y 192–576).
// Vérité des repères (CaptureExt.Verites) : x' = x / 2 + (0 ou 384), y' = y / 2 + 192 (y vers le bas).
// Sert à vérifier le refus de plusieurs visages (spec §4.4) ; le mouvement synthétique s'applique
// ensuite à toute l'image (GLSL TOP mouvement_test).
out vec4 fragColor;

vec3 moyenne0(ivec2 s)
{
	return 0.25 * (texelFetch(sTD2DInputs[0], s, 0).rgb + texelFetch(sTD2DInputs[0], s + ivec2(1, 0), 0).rgb
		+ texelFetch(sTD2DInputs[0], s + ivec2(0, 1), 0).rgb + texelFetch(sTD2DInputs[0], s + ivec2(1, 1), 0).rgb);
}

vec3 moyenne1(ivec2 s)
{
	return 0.25 * (texelFetch(sTD2DInputs[1], s, 0).rgb + texelFetch(sTD2DInputs[1], s + ivec2(1, 0), 0).rgb
		+ texelFetch(sTD2DInputs[1], s + ivec2(0, 1), 0).rgb + texelFetch(sTD2DInputs[1], s + ivec2(1, 1), 0).rgb);
}

void main()
{
	ivec2 q = ivec2(gl_FragCoord.xy);          // pixels, rangée 0 = bas (même sens que les entrées)
	vec3 col = vec3(1.0);
	if (q.y >= 192 && q.y < 576) {
		if (q.x < 384)
			col = moyenne0(2 * ivec2(q.x, q.y - 192));
		else
			col = moyenne1(2 * ivec2(q.x - 384, q.y - 192));
	}
	fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
