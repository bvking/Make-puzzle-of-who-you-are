// fran_transport.frag — rajeunissement avancé FRAN en direct (jalon J8) : Δ transporté, pondéré.
// Δ_k (k = 1 : A′, −5 ans ; k = 2 : A″, −10 ans) calculé UNE fois par le worker sur l'image figée,
// masqué (boîte E.1, fondu de l'ovale nul sur le bord du maillage, bouche et yeux de l'image figée,
// accessoires), teint corrigé (jamais d'éclaircissement), stocké en 512² demi-flottant. Échantillonnage
// bilinéaire (sans mipmap), bord tenu.
// Sortie : Δ = w1·Δ1 + w2·Δ2 (signé, en niveaux sRGB / 255), w = poids de la force s × gain du direct
// (pose, vitesse, lissé), calculés par FranExt. Cible du Render TOP : rgba32float, fond 0, sans mélange.
// Additif en sRGB : l'image courante + Δ, avant la retouche R2 (shader fran_ajout).
uniform sampler2D sDelta1;
uniform sampler2D sDelta2;
uniform vec4 uPoids;   // x : w1, y : w2 (gain compris), z : actif, w : inutilisé

in vec2 vUV;
out vec4 oFragColor;

void main()
{
	TDCheckDiscard();
	vec3 d = vec3(0.0);
	if (uPoids.z > 0.5)
		d = uPoids.x * texture(sDelta1, vUV).rgb + uPoids.y * texture(sDelta2, vUV).rgb;
	oFragColor = TDOutputSwizzle(vec4(d, 1.0));
}
