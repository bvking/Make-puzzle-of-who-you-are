// morph2d.vert — « Morphing complet » 2D, jalon J2 (spec §4.9 étape 2).
// Position d'un sommet à l'instant t (même formule que morph_geometrie.sommets_a, référence CPU) :
//   P(t) = mix(centre(t) + échelle(t) · R(angle(t)) · mix(formeA, formeB, t), bord, k)
// centre linéaire, ln(échelle) linéaire (échelle géométrique), angle linéaire par le chemin court
// (l'angle de B est déjà déroulé dans uCadreB). Repère : pixels de l'image 768², y vers le BAS ;
// monde = (x, 768 - y, 0) pour la caméra orthographique (origine en bas à gauche, largeur 768).
// Uniformes (page Vectors) :
//   uCadreA, uCadreB : (cx, cy, ln échelle, angle) des cadres des coins des yeux de A et de B
//   uMelange         : x = t géométrique, y = poids w de B, z = biais LOD, w = 1 pour OKLab
// Attributs (page Attributes) : Formeab, Bordk, Uvab (voir maillage_sop_callbacks).

uniform vec4 uCadreA;
uniform vec4 uCadreB;
uniform vec4 uMelange;

out vec4 vUvab;

const float TAILLE = 768.0;

void main()
{
	float t = uMelange.x;
	vec4 formes = TDAttrib_Formeab();
	vec4 bordk = TDAttrib_Bordk();
	vec2 forme = mix(formes.xy, formes.zw, t);
	vec4 cadre = mix(uCadreA, uCadreB, t);
	float echelle = exp(cadre.z);
	float c = cos(cadre.w);
	float s = sin(cadre.w);
	vec2 p = cadre.xy + echelle * vec2(c * forme.x - s * forme.y, s * forme.x + c * forme.y);
	p = mix(p, bordk.xy, bordk.z);
	vUvab = TDAttrib_Uvab();
	vec4 worldSpacePos = TDDeform(vec3(p.x, TAILLE - p.y, 0.0));
	gl_Position = TDWorldToProj(worldSpacePos);
#ifndef TD_PICKING_ACTIVE
#else // TD_PICKING_ACTIVE
	// This will automatically write out the nessessary values
	// for this shader to work with picking.
	TDWritePickingValues();
#endif // TD_PICKING_ACTIVE
}
