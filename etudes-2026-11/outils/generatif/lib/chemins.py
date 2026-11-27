"""chemins.py — emplacements par défaut des études génératives (aucun chemin propre à une machine).

Tout ce qui est lourd ou produit localement (poids des modèles, portraits préparés, sorties) vit sous
``<dépôt>/work/``, dossier déjà ignoré par le ``.gitignore`` du dépôt. Chaque emplacement se surcharge
par une variable d'environnement :

=====================  ==========================================  =========================================
Variable               Défaut                                      Contenu
=====================  ==========================================  =========================================
``ETUDES_DEPOT``       dépôt détecté en remontant depuis ce        racine du dépôt (contient le dossier
                       fichier                                     « Taquin deux visages interpolés »)
``ETUDES_TRAVAIL``     ``<dépôt>/work``                            dossier de travail local
``FACESWAP_MODELS``    ``<travail>/modeles``                       poids ONNX / .task (voir MODELES.md)
``ETUDES_ENTREES``     ``<travail>/rendus/inputs``                 ``prepared-<id>.png`` + ``landmarks.json``
                                                                   écrits par ``banc-rendu/render.mjs``
``ETUDES_SORTIES``     ``<travail>/generatif``                     images et mesures produites ici
``FACEFUSION_SRC``     ``<travail>/sources/facefusion``            fichier de référence FaceFusion
                                                                   (``facefusion/processors/live_portrait.py``)
``NAV_DONNEES``        ``<travail>/navigateur/data``               tenseurs précalculés du banc navigateur
=====================  ==========================================  =========================================

Portraits autorisés pour les essais génératifs : p03, p04 et p05 seulement (anonymes, licences CC). Les
portraits p01 et p02 (portraits officiels de personnalités politiques) sont exclus de tout essai génératif.
"""
from __future__ import annotations

import os

APP_DIR = "Taquin deux visages interpolés"

# Identifiant du banc (qa/internet-five/manifest.json) → code du fichier. JAMAIS p01 / p02.
PORTRAITS_AUTORISES = {"open-laugh": "p03", "brow-frown": "p04", "closed-eyes": "p05"}


def _remonter(depart: str):
    d = os.path.abspath(depart)
    while True:
        if os.path.isdir(os.path.join(d, APP_DIR)):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def _depot() -> str:
    env = os.environ.get("ETUDES_DEPOT")
    if env:
        return os.path.abspath(env)
    trouve = _remonter(os.path.dirname(os.path.abspath(__file__))) or _remonter(os.getcwd())
    # repli : dossier courant (le message d'erreur des fonctions appelantes indiquera le fichier manquant)
    return trouve or os.getcwd()


DEPOT = _depot()
TRAVAIL = os.path.abspath(os.environ.get("ETUDES_TRAVAIL", os.path.join(DEPOT, "work")))
MODELES = os.path.abspath(os.environ.get("FACESWAP_MODELS", os.path.join(TRAVAIL, "modeles")))
ENTREES = os.path.abspath(os.environ.get("ETUDES_ENTREES", os.path.join(TRAVAIL, "rendus", "inputs")))
SORTIES = os.path.abspath(os.environ.get("ETUDES_SORTIES", os.path.join(TRAVAIL, "generatif")))
FACEFUSION_SRC = os.path.abspath(os.environ.get("FACEFUSION_SRC", os.path.join(TRAVAIL, "sources", "facefusion")))
NAV_DONNEES = os.path.abspath(os.environ.get("NAV_DONNEES", os.path.join(TRAVAIL, "navigateur", "data")))
APP = os.path.join(DEPOT, APP_DIR)
QA_INTERNET_FIVE = os.path.join(APP, "qa", "internet-five")


def verifier_portrait(cle: str) -> str:
    """Refuse tout portrait hors de la liste autorisée (p01 et p02 en particulier)."""
    if cle not in PORTRAITS_AUTORISES:
        raise ValueError(f"portrait interdit ou inconnu pour les essais génératifs : {cle!r} "
                         f"(autorisés : {', '.join(PORTRAITS_AUTORISES)})")
    return cle


def portrait_prepare(cle: str, entrees: str = None) -> str:
    """Chemin de ``prepared-<clé>.png`` (portrait préparé 768² sur blanc, écrit par le banc de rendu)."""
    verifier_portrait(cle)
    chemin = os.path.join(entrees or ENTREES, f"prepared-{cle}.png")
    if not os.path.exists(chemin):
        raise FileNotFoundError(f"{chemin} absent : lancer d'abord banc-rendu/render.mjs --inputs-only "
                                f"(voir outils/generatif/README.md) ou régler ETUDES_ENTREES")
    return chemin
