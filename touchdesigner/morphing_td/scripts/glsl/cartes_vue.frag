// cartes_vue.frag — écran technique du jalon J1 : cartes de préparation d'un visage.
// Entrées (Select TOP de apercu, chargées par donnees/cartes) :
//   0 couleurs prolongées (RVB 8 bits)   1 alpha (16 bits fixe)   2 distance signée (demi-flottant, px)
//   3 cheveux, confiance classe 1        4 accessoires, confiance classe 5
// Quatre tuiles carrées en ligne : alpha | distance signée | cheveux | accessoires.
// Couleurs de superposition choisies hors de la photo (vert, magenta, jaune) sur un portrait
// assombri à 35 % ; les tuiles « données » (alpha, distance) n'ont pas de fond photo.
uniform vec4 uTuiles;   // x : côté d'une tuile, y : écart, z : marge gauche, w : bas des tuiles (px)

out vec4 fragColor;

vec3 portraitSombre(vec2 uv)
{
	vec3 c = texture(sTD2DInputs[0], uv).rgb;
	return vec3(dot(c, vec3(0.2126, 0.7152, 0.0722)) * 0.35);
}

void main()
{
	vec2 px = vUV.st * uTDOutputInfo.res.zw;
	vec3 col = vec3(0.09);
	float cote = uTuiles.x;
	float pas = uTuiles.x + uTuiles.y;
	float x = px.x - uTuiles.z;
	float y = px.y - uTuiles.w;
	float i = floor(x / pas);
	float lx = x - i * pas;
	if (i >= 0.0 && i < 4.0 && lx < cote && y >= 0.0 && y < cote) {
		vec2 uv = vec2(lx, y) / cote;   // (0, 0) en bas à gauche, comme les textures du projet
		if (i < 0.5) {
			col = vec3(texture(sTD2DInputs[1], uv).r);
		} else if (i < 1.5) {
			float d = texture(sTD2DInputs[2], uv).r;               // pixels de l'image 768
			float m = clamp(abs(d) / 96.0, 0.0, 1.0);
			col = d < 0.0 ? mix(vec3(0.08, 0.14, 0.28), vec3(0.20, 0.55, 1.00), m)
			              : mix(vec3(0.28, 0.12, 0.05), vec3(1.00, 0.45, 0.10), m);
			float w = max(fwidth(d), 1e-4);
			float iso = abs(fract(d / 16.0 + 0.5) - 0.5) * 16.0;   // distance à la ligne de 16 px la plus proche
			col *= mix(0.55, 1.0, smoothstep(0.0, 1.5 * w, iso));
			col = mix(col, vec3(1.0, 1.0, 0.0), 1.0 - smoothstep(0.5 * w, 1.5 * w, abs(d)));
		} else if (i < 2.5) {
			float c = texture(sTD2DInputs[3], uv).r;
			col = mix(portraitSombre(uv), vec3(0.0, 1.0, 0.0), c);
		} else {
			float c = texture(sTD2DInputs[4], uv).r;
			col = mix(portraitSombre(uv), vec3(1.0, 0.0, 1.0), c);
		}
	}
	fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
