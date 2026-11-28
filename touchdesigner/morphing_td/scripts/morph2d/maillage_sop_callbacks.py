"""
Script SOP « maillage_sop » : maillage du « Morphing complet » 2D (jalon J2, spec §4.9).

Construit UNE fois par paire (le SOP ne recuit que si la paire, les données ou l'état
d'enregistrement changent ; jamais à chaque trame) :
  points     : 478 repères + n anneau de tête + n anneau extérieur (55 %) + n bord, n = 36 ou 72
               (paramètre Rayons) : 586 ou 694 points
  triangles  : 216 (ou 396) de cadre, puis 852 de peau, yeux (éventail ou bande) et bouche
               (bande), dans cet ordre (ordre de la V20 quand le test de profondeur est éteint)
  attributs de point (lus par le GLSL MAT, page Attributes) :
    P        position de A en monde (x, 768 - y, 0), pour le viewer seulement
    Formeab  forme normalisée de A (xy) et de B (zw) dans le repère des coins des yeux
    Bordk    point fixe du bord (xy), coefficient k vers ce point (z) : 0 visage et anneau,
             0,55 anneau extérieur, 1 bord ; w = niveau de profondeur × 0,25 (anneaux derrière
             l'ovale : 0 visage, 0,25 anneau, 0,5 extérieur, 0,75 bord), J3
    Posea, Poseb  frontale 3D de A et de B pour le trajet de pose (xyz) et profondeur
             normalisée z / échelle du cadre 2D (w), J3
    Uvab     uvA (xy) et uvB (zw), v = 1 - y/768
Les valeurs viennent de parent.Morph.Attributs() (module morph_geometrie). Pendant
l'enregistrement du .toe (parent.App.ext.AppExt.Sauvegarde), le SOP est vide : aucune donnée
de visage n'est sauvegardée.

me - this DAT
scriptOp - the OP which is cooking
"""

# press 'Setup Parameters' in the OP to call this function to re-create 
# the parameters
def onSetupParameters(scriptOp: scriptSOP):
	"""
	Called to setup custom parameters for the Script SOP.
	"""
	# Aucun paramètre propre : les réglages sont sur le COMP morph2d (parent.Morph).
	return

def onPulse(par: Par):
	"""
	Called when a custom pulse parameter is pushed.
	
	Args:
		par: The parameter that was pulsed
	"""
	return

def onCook(scriptOp: scriptSOP):
	"""
	Called when the Script SOP needs to cook.

	"""
	scriptOp.clear()
	if parent.App.ext.AppExt.Sauvegarde:
		return
	g = parent.Morph.Attributs()
	attribs = scriptOp.pointAttribs
	attribs.create('Formeab', (0.0, 0.0, 0.0, 0.0))
	attribs.create('Bordk', (0.0, 0.0, 0.0, 0.0))
	attribs.create('Uvab', (0.0, 0.0, 0.0, 0.0))
	attribs.create('Posea', (0.0, 0.0, 0.0, 0.0))
	attribs.create('Poseb', (0.0, 0.0, 0.0, 0.0))
	formes, bord, uv, p, posea, poseb = (g[k].tolist() for k in ('formes', 'bord', 'uv', 'p', 'posea', 'poseb'))
	points = []
	for i in range(len(p)):
		pt = scriptOp.appendPoint()
		pt.P = p[i]
		pt.Formeab = formes[i]
		pt.Bordk = bord[i]
		pt.Uvab = uv[i]
		pt.Posea = posea[i]
		pt.Poseb = poseb[i]
		points.append(pt)
	for i0, i1, i2 in g['triangles'].tolist():
		poly = scriptOp.appendPoly(3, closed=True, addPoints=False)
		poly[0].point = points[i0]
		poly[1].point = points[i1]
		poly[2].point = points[i2]
	return

def onGetCookLevel(scriptOp: scriptSOP) -> CookLevel:
	"""
	Sets the scriptOp's cook level, the conditions necessary to cause a cook.

	Return one of the following:
		CookLevel.AUTOMATIC - inputs changed and output being used. 
							 TD default behavior.
		CookLevel.ON_CHANGE - inputs changed, output used or not.
		CookLevel.WHEN_USED - every frame when output is being used
		CookLevel.ALWAYS - every frame
	"""

	return CookLevel.AUTOMATIC
