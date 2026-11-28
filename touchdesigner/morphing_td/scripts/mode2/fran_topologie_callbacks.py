"""
Script SOP « fran/maillage/topologie » : maillage du transport du Δ FRAN (jalon J8).

Topologie FIXE de MediaPipe (data/topology.json, 852 triangles de peau, bobinage d'origine) sur 478 points
placés à l'origine : AUCUNE donnée de visage dans ce SOP. Chaque point porte Pidx (numéro du repère) ; le
vertex shader (fran_transport.vert) lit sa position courante (uPos) et sa coordonnée de texture figée (uUV)
à cet index. Construit une seule fois ; vide pendant l'enregistrement du .toe (contrat de AppExt).

me - this DAT
scriptOp - the OP which is cooking
"""

# press 'Setup Parameters' in the OP to call this function to re-create 
# the parameters
def onSetupParameters(scriptOp: scriptSOP):
	"""
	Called to setup custom parameters for the Script SOP.
	"""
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
	tri = parent.App.op('donnees').Topology()['triangles']
	scriptOp.pointAttribs.create('Pidx', 0.0)
	points = []
	for i in range(478):
		pt = scriptOp.appendPoint()
		pt.P = (0.0, 0.0, 0.0)
		pt.Pidx = float(i)
		points.append(pt)
	for i0, i1, i2 in tri:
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
