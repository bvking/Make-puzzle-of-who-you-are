// morph2d.vert — « Morphing complet » 2D, jalons J2 et J3 (spec §4.9 étape 2).
// Position et profondeur d'un sommet à l'instant t (mêmes formules que morph_geometrie.sommets_3d,
// la référence CPU) :
//   trajet de pose 3D (drapeau Pose, uOptions.x = 1) :
//     P(t) = c(t) + s(t) · R(slerp(qA, qB, t)) · mix(frontaleA, frontaleB, t)      (x, y, z)
//     c linéaire, ln s linéaire (échelle géométrique), slerp par le chemin court
//   cadre 2D des yeux (V20, uOptions.x = 0) :
//     P(t) = centre(t) + échelle(t) · R(angle(t)) · mix(formeA, formeB, t)          (x, y)
//     z(t) = mix(zA / échelleA, zB / échelleB, t) · échelle(t)
//   puis P = mix(P, bord, k) (anneau extérieur et bord du cadre) et z += niveau · S, anneaux
//   derrière l'ovale (S = écart moyen des yeux, uOptions.z ; niveau = Bordk.w).
// Repère : pixels de l'image 768², y vers le BAS, z positif en s'éloignant de la caméra ;
// monde = (x, 768 − y, −z · uOptions.w) pour la caméra orthographique (origine en bas à gauche,
// largeur 768). Le test de profondeur (drapeau Profondeur, uOptions.y) est réglé sur le GLSL MAT.
// Uniformes (page Vectors) :
//   uCadreA, uCadreB : (cx, cy, ln échelle, angle) des cadres 2D des coins des yeux
//   uMelange         : x = t géométrique, y = poids w de B, z = biais LOD, w = 1 pour OKLab
//   uPoseA, uPoseB   : (cx, cy, cz, ln échelle) des cadres de pose 3D
//   uQuatA, uQuatB   : quaternions (x, y, z, w) des poses, B dans le même hémisphère que A
//   uOptions         : x = trajet de pose, y = profondeur, z = S en px, w = échelle de profondeur
// Attributs (page Attributes) : Formeab, Bordk, Uvab, Posea, Poseb (voir maillage_sop_callbacks).

uniform vec4 uCadreA;
uniform vec4 uCadreB;
uniform vec4 uMelange;
uniform vec4 uPoseA;
uniform vec4 uPoseB;
uniform vec4 uQuatA;
uniform vec4 uQuatB;
uniform vec4 uOptions;

out vec4 vUvab;

const float TAILLE = 768.0;

// slerpQuaternion du prototype (chemin court ; interpolation normalisée si presque égaux).
vec4 slerpQuat(vec4 a, vec4 b, float t)
{
	float c = dot(a, b);
	if (c < 0.0) { b = -b; c = -c; }
	if (c > 0.9995)
		return normalize(mix(a, b, t));
	float angle = acos(min(1.0, c));
	return (a * sin((1.0 - t) * angle) + b * sin(t * angle)) / sin(angle);
}

// Rotation d'un vecteur par un quaternion unitaire (x, y, z, w) : identique à R(q) · v.
vec3 tourner(vec4 q, vec3 v)
{
	vec3 uv = cross(q.xyz, v);
	return v + 2.0 * (q.w * uv + cross(q.xyz, uv));
}

void main()
{
	float t = uMelange.x;
	vec4 formes = TDAttrib_Formeab();
	vec4 bordk = TDAttrib_Bordk();
	vec4 posea = TDAttrib_Posea();
	vec4 poseb = TDAttrib_Poseb();
	vec4 cadre = mix(uCadreA, uCadreB, t);
	float echelle = exp(cadre.z);
	vec2 p;
	float z;
	if (uOptions.x > 0.5) {
		vec4 q = slerpQuat(uQuatA, uQuatB, t);
		vec3 centre = mix(uPoseA.xyz, uPoseB.xyz, t);
		float s = exp(mix(uPoseA.w, uPoseB.w, t));
		vec3 P = centre + s * tourner(q, mix(posea.xyz, poseb.xyz, t));
		p = P.xy;
		z = P.z;
	} else {
		vec2 forme = mix(formes.xy, formes.zw, t);
		float c = cos(cadre.w);
		float s = sin(cadre.w);
		p = cadre.xy + echelle * vec2(c * forme.x - s * forme.y, s * forme.x + c * forme.y);
		z = mix(posea.w, poseb.w, t) * echelle;
	}
	p = mix(p, bordk.xy, bordk.z);
	z += bordk.w * uOptions.z;
	float zMonde = uOptions.y > 0.5 ? -z * uOptions.w : 0.0;
	vUvab = TDAttrib_Uvab();
	vec4 worldSpacePos = TDDeform(vec3(p.x, TAILLE - p.y, zMonde));
	gl_Position = TDWorldToProj(worldSpacePos);
#ifndef TD_PICKING_ACTIVE
#else // TD_PICKING_ACTIVE
	// This will automatically write out the nessessary values
	// for this shader to work with picking.
	TDWritePickingValues();
#endif // TD_PICKING_ACTIVE
}
