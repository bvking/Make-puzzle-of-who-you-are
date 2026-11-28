// mouvement_test.frag — source TEST du direct (COMP capture) : portrait public préparé (p03, p04
// ou p05) animé par un mouvement de tête synthétique, fonction exacte du numéro de trame.
// Coordonnées image en pixels, y vers le bas (convention des repères), c = centre :
//   image(q) = c + s·R(θ)·(p − c) + t   ⇒   p = c + R(−θ)·(q − c − t) / s
// Hors de l'image source : blanc opaque (portrait préparé sur fond blanc).
// Marqueur de trame (optionnel) : les 24 bits de uTrame.x en carrés noir/blanc de 8 px en haut à
// gauche (y < 8 px), pour vérifier que la Cache TOP montre bien l'image F des repères.
uniform vec4 uMouv;    // tx, ty (px, y vers le bas), theta (rad), s
uniform vec4 uTrame;   // x = numéro de trame (entier < 2^24), y = marqueur actif (0/1)
out vec4 fragColor;

void main()
{
	vec2 res = uTDOutputInfo.res.zw;
	vec2 q = vec2(vUV.s * res.x, (1.0 - vUV.t) * res.y);
	vec2 c = 0.5 * res;
	float ct = cos(uMouv.z), st = sin(uMouv.z);
	vec2 d = (q - c - uMouv.xy) / uMouv.w;
	vec2 p = c + vec2(ct * d.x + st * d.y, -st * d.x + ct * d.y);
	vec2 uv = vec2(p.x / res.x, 1.0 - p.y / res.y);
	vec3 col = vec3(1.0);
	if (uv.x >= 0.0 && uv.x <= 1.0 && uv.y >= 0.0 && uv.y <= 1.0)
		col = texture(sTD2DInputs[0], uv).rgb;
	if (uTrame.y > 0.5 && q.y < 8.0 && q.x < 192.0) {
		int bit = int(floor(q.x / 8.0));
		int n = int(uTrame.x + 0.5);
		col = vec3(((n >> bit) & 1) == 1 ? 0.0 : 1.0);
	}
	fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
