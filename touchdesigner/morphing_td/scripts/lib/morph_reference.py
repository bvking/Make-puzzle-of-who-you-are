"""Rendu CPU de référence du « Morphing complet » 2D (spec §8.2, numpy, lent : tests seulement).

Même géométrie (morph_geometrie) et même équation de mélange que le GPU :
  - rastérisation barycentrique aux centres des pixels, triangles dans l'ordre (cadre puis
    visage), sans test de profondeur (comme la V20 et le GLSL MAT au J2) ;
  - échantillonnage bilinéaire des portraits préparés (centres des texels en i + 0,5, bords tenus) ;
  - mélange en OKLab (drapeau Oklab) ou en lumière linéaire (V20) ; sortie sRGB 8 bits arrondie ;
  - extrémités exactes : t ≤ 0,0001 → A, t ≥ 0,9999 → B.
Aucune image n'est écrite par ce module.
"""
import numpy as np

from morph_geometrie import TAILLE, sommets_a

SEUIL_EXTREMITE = 0.0001


def vers_lineaire(c):
	return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def vers_srgb(c):
	c = np.clip(c, 0.0, 1.0)
	return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def srgb_vers_oklab(c):
	l = vers_lineaire(c)
	lms = np.stack([
		0.4122214708 * l[..., 0] + 0.5363325363 * l[..., 1] + 0.0514459929 * l[..., 2],
		0.2119034982 * l[..., 0] + 0.6806995451 * l[..., 1] + 0.1073969566 * l[..., 2],
		0.0883024619 * l[..., 0] + 0.2817188376 * l[..., 1] + 0.6299787005 * l[..., 2]], axis=-1)
	lms = np.cbrt(lms)
	return np.stack([
		0.2104542553 * lms[..., 0] + 0.7936177850 * lms[..., 1] - 0.0040720468 * lms[..., 2],
		1.9779984951 * lms[..., 0] - 2.4285922050 * lms[..., 1] + 0.4505937099 * lms[..., 2],
		0.0259040371 * lms[..., 0] + 0.7827717662 * lms[..., 1] - 0.8086757660 * lms[..., 2]], axis=-1)


def oklab_vers_srgb(c):
	l = c[..., 0] + 0.3963377774 * c[..., 1] + 0.2158037573 * c[..., 2]
	m = c[..., 0] - 0.1055613458 * c[..., 1] - 0.0638541728 * c[..., 2]
	s = c[..., 0] - 0.0894841775 * c[..., 1] - 1.2914855480 * c[..., 2]
	l, m, s = l ** 3, m ** 3, s ** 3
	return vers_srgb(np.stack([
		4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
		-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
		-0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s], axis=-1))


def melanger(a, b, w, oklab=True):
	"""Équation de mélange J2 (une seule) : a, b sRGB 0..1 ; w poids de B."""
	if w <= 0:
		return a
	if w >= 1:
		return b
	if oklab:
		return oklab_vers_srgb(srgb_vers_oklab(a) * (1 - w) + srgb_vers_oklab(b) * w)
	return vers_srgb(vers_lineaire(a) * (1 - w) + vers_lineaire(b) * w)


def bilineaire(image, x, y):
	"""image (H, W, C) float, ligne 0 en HAUT ; x, y en pixels (centre du texel i en i + 0,5)."""
	h, w = image.shape[:2]
	fx = np.clip(x - 0.5, 0, w - 1)
	fy = np.clip(y - 0.5, 0, h - 1)
	x0 = np.floor(fx).astype(np.int64)
	y0 = np.floor(fy).astype(np.int64)
	x1 = np.minimum(x0 + 1, w - 1)
	y1 = np.minimum(y0 + 1, h - 1)
	ax = (fx - x0)[..., None]
	ay = (fy - y0)[..., None]
	haut = image[y0, x0] * (1 - ax) + image[y0, x1] * ax
	bas = image[y1, x0] * (1 - ax) + image[y1, x1] * ax
	return haut * (1 - ay) + bas * ay


def rendre(modele, image_a, image_b, t, oklab=True):
	"""Image (768, 768, 3) uint8, ligne 0 en haut. image_* : uint8 (768, 768, ≥3)."""
	if t <= SEUIL_EXTREMITE:
		return image_a[..., :3].copy()
	if t >= 1 - SEUIL_EXTREMITE:
		return image_b[..., :3].copy()
	ia = image_a[..., :3].astype(np.float64) / 255
	ib = image_b[..., :3].astype(np.float64) / 255
	cible = sommets_a(modele, t)
	src_a, src_b = modele['bruts_a'], modele['bruts_b']
	uv = np.zeros((TAILLE, TAILLE, 4))
	couvert = np.zeros((TAILLE, TAILLE), dtype=bool)
	for i0, i1, i2 in modele['triangles']:
		p0, p1, p2 = cible[i0], cible[i1], cible[i2]
		det = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p2[0] - p0[0]) * (p1[1] - p0[1])
		if not abs(det) > 1e-12:
			continue
		x0 = max(0, int(np.floor(min(p0[0], p1[0], p2[0]))))
		x1 = min(TAILLE - 1, int(np.ceil(max(p0[0], p1[0], p2[0]))))
		y0 = max(0, int(np.floor(min(p0[1], p1[1], p2[1]))))
		y1 = min(TAILLE - 1, int(np.ceil(max(p0[1], p1[1], p2[1]))))
		if x1 < x0 or y1 < y0:
			continue
		ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
		px, py = xs + 0.5, ys + 0.5
		b1 = ((px - p0[0]) * (p2[1] - p0[1]) - (p2[0] - p0[0]) * (py - p0[1])) / det
		b2 = ((p1[0] - p0[0]) * (py - p0[1]) - (px - p0[0]) * (p1[1] - p0[1])) / det
		b0 = 1 - b1 - b2
		dedans = (b0 >= -1e-9) & (b1 >= -1e-9) & (b2 >= -1e-9)
		if not dedans.any():
			continue
		b0, b1, b2 = b0[dedans], b1[dedans], b2[dedans]
		yy, xx = ys[dedans], xs[dedans]
		for k, src in ((0, src_a), (2, src_b)):
			uv[yy, xx, k] = b0 * src[i0, 0] + b1 * src[i1, 0] + b2 * src[i2, 0]
			uv[yy, xx, k + 1] = b0 * src[i0, 1] + b1 * src[i1, 1] + b2 * src[i2, 1]
		couvert[yy, xx] = True
	a = bilineaire(ia, uv[..., 0], uv[..., 1])
	b = bilineaire(ib, uv[..., 2], uv[..., 3])
	sortie = melanger(a, b, t, oklab)
	sortie[~couvert] = 1.0      # composite sur blanc opaque
	return np.round(np.clip(sortie, 0, 1) * 255).astype(np.uint8)
