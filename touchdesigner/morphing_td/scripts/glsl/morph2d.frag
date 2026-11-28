// morph2d.frag — mélange du « Morphing complet » 2D, jalon J2 (spec §4.9 étape 4).
// Une seule équation, partagée avec le rendu CPU de référence (morph_reference.melanger) :
//   w <= 0 -> A exact ; w >= 1 -> B exact ;
//   sinon OKLab (prototype « fondu », FIX_PERCEPTUAL_PACING, uMelange.w = 1)
//   ou lumière linéaire (V20, uMelange.w = 0).
// Les deux bandes, la cavité de la bouche, la silhouette et la visibilité arrivent au J3, chacune
// derrière son drapeau. Précision haute (float 32 bits du GLSL 4.60).
// Échantillonnage : chaque source avec ses propres UV, mipmaps trilinéaires (page Samplers) et biais
// LOD uMelange.z (spec §5.5 : -0,5).
// OKLab : Björn Ottosson, 2020 (domaine public / MIT) ; mêmes constantes que texture-bands.mjs.

uniform sampler2D sPortraitA;
uniform sampler2D sPortraitB;
uniform vec4 uMelange;

in vec4 vUvab;
out vec4 oFragColor;

vec3 versLineaire(vec3 c)
{
	vec3 bas = c / 12.92;
	vec3 haut = pow((c + 0.055) / 1.055, vec3(2.4));
	return mix(bas, haut, step(vec3(0.04045), c));
}

vec3 versSrgb(vec3 c)
{
	c = clamp(c, vec3(0.0), vec3(1.0));
	vec3 bas = c * 12.92;
	vec3 haut = 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055;
	return mix(bas, haut, step(vec3(0.0031308), c));
}

vec3 srgbVersOklab(vec3 c)
{
	vec3 l = versLineaire(c);
	vec3 lms = pow(max(vec3(
		0.4122214708 * l.r + 0.5363325363 * l.g + 0.0514459929 * l.b,
		0.2119034982 * l.r + 0.6806995451 * l.g + 0.1073969566 * l.b,
		0.0883024619 * l.r + 0.2817188376 * l.g + 0.6299787005 * l.b), vec3(0.0)), vec3(1.0 / 3.0));
	return vec3(
		0.2104542553 * lms.x + 0.7936177850 * lms.y - 0.0040720468 * lms.z,
		1.9779984951 * lms.x - 2.4285922050 * lms.y + 0.4505937099 * lms.z,
		0.0259040371 * lms.x + 0.7827717662 * lms.y - 0.8086757660 * lms.z);
}

vec3 oklabVersSrgb(vec3 c)
{
	vec3 lms = vec3(
		c.x + 0.3963377774 * c.y + 0.2158037573 * c.z,
		c.x - 0.1055613458 * c.y - 0.0638541728 * c.z,
		c.x - 0.0894841775 * c.y - 1.2914855480 * c.z);
	lms = lms * lms * lms;
	return versSrgb(vec3(
		4.0767416621 * lms.x - 3.3077115913 * lms.y + 0.2309699292 * lms.z,
		-1.2684380046 * lms.x + 2.6097574011 * lms.y - 0.3413193965 * lms.z,
		-0.0041960863 * lms.x - 0.7034186147 * lms.y + 1.7076147010 * lms.z));
}

void main()
{
	TDCheckDiscard();
	float w = uMelange.y;
	vec3 a = texture(sPortraitA, vUvab.xy, uMelange.z).rgb;
	vec3 b = texture(sPortraitB, vUvab.zw, uMelange.z).rgb;
	vec3 couleur;
	if (w <= 0.0)
		couleur = a;
	else if (w >= 1.0)
		couleur = b;
	else if (uMelange.w > 0.5)
		couleur = oklabVersSrgb(mix(srgbVersOklab(a), srgbVersOklab(b), w));
	else
		couleur = versSrgb(mix(versLineaire(a), versLineaire(b), w));
	vec4 color = vec4(couleur, 1.0);
	TDAlphaTest(color.a);
	oFragColor = TDOutputSwizzle(color);
}
