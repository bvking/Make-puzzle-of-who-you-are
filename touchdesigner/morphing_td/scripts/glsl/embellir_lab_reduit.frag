// embellir_lab_reduit.frag — Lab réduit pour les grands flous (σ2 = 5,5 k et σ3 = 22 k) : moyenne de
// chaque bloc R × R du Lab pleine résolution (R = largeur d'entrée / largeur de sortie, réglage
// Reduction de mode2_embellir). Les deux flous sont ensuite calculés à 1/R de la résolution, puis
// relus en bilinéaire par la retouche : écart négligeable pour des flous de σ ≥ 5 px, coût ÷ R³.
// Entrée 0 : Lab (rgba32float, pleine résolution). Sortie rgba32float.
layout(location = 0) out vec4 fragColor;

void main()
{
	ivec2 q = ivec2(gl_FragCoord.xy);
	int R = max(1, int(uTD2DInfos[0].res.z / uTDOutputInfo.res.z + 0.5));
	ivec2 n = ivec2(uTD2DInfos[0].res.zw) - 1;
	vec3 a = vec3(0.0);
	for (int j = 0; j < R; j++)
		for (int i = 0; i < R; i++)
			a += texelFetch(sTD2DInputs[0], min(q * R + ivec2(i, j), n), 0).rgb;
	fragColor = TDOutputSwizzle(vec4(a / float(R * R), 1.0));
}
