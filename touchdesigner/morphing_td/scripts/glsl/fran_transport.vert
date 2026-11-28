// fran_transport.vert — rajeunissement avancé FRAN en direct (jalon J8) : transport du Δ par le maillage.
// Le maillage MediaPipe (852 triangles de peau, topologie fixe, aucune donnée de visage dans le SOP : un
// attribut Pidx = numéro du repère) est posé sur les repères AFFICHÉS de l'image courante (calés sur
// l'image de la Cache TOP, lissés comme le mode 2), et chaque sommet garde la coordonnée de texture de SON
// repère dans l'image FIGÉE, passée par l'affine du recadrage FRAN (espace du Δ, v = 1 − y/1024).
// Le Δ figé suit ainsi le visage : rendu de référence CPU = worker/fran_delta.transporter().
// Profondeur comme au J3 : z MediaPipe des repères courants (négatif = plus près de la caméra), test de
// profondeur du GLSL MAT, faces arrière non éliminées (cullface « neither », comme morph2d) : sur une tête
// tournée, les triangles repliés du côté caché passent derrière ceux du côté visible.
// Uniformes : uPos (texture buffer, 478 × (x, y px y vers le HAUT, z px)), uUV (478 × (u, v)),
//             uProf.x = échelle de profondeur (monde par px).
// Attribut (page Attributes) : Pidx (float).
uniform samplerBuffer uPos;
uniform samplerBuffer uUV;
uniform vec4 uProf;

out vec2 vUV;

void main()
{
	int i = int(TDAttrib_Pidx() + 0.5);
	vec3 p = texelFetch(uPos, i).xyz;
	vUV = texelFetch(uUV, i).xy;
	vec4 worldSpacePos = TDDeform(vec3(p.x, p.y, -p.z * uProf.x));
	gl_Position = TDWorldToProj(worldSpacePos);
#ifndef TD_PICKING_ACTIVE
#else // TD_PICKING_ACTIVE
	TDWritePickingValues();
#endif // TD_PICKING_ACTIVE
}
