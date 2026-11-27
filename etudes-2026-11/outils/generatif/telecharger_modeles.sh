#!/usr/bin/env bash
# telecharger_modeles.sh — télécharge les modèles des études génératives depuis leurs sources officielles,
# contrôle chaque empreinte SHA-256 et range les fichiers hors de git (défaut : <dépôt>/work/).
#
# Usage : ./telecharger_modeles.sh --licences-lues [swap] [edition] [navigateur] [tout]
#   swap        chaîne de changement de visage (Mode 1) : 6 fichiers + archive antelopev2 (≈ 2,1 Go)
#   edition     FRAN, LivePortrait, FairFace, MediaPipe (Mode 2, « visage opposé ») + fichier source FaceFusion (≈ 0,56 Go ;
#               l'archive antelopev2 est aussi nécessaire, pour genderage : elle est téléchargée si elle manque)
#   navigateur  paquet npm onnxruntime-web 1.31.1 (≈ 35 Mo), extrait pour le banc navigateur
#   tout        les trois
# Dossiers : FACESWAP_MODELS (défaut <travail>/modeles), <travail> = ETUDES_TRAVAIL (défaut <dépôt>/work),
#            FACEFUSION_SRC (défaut <travail>/sources/facefusion), NAV_VENDOR_RACINE (défaut <travail>/navigateur/vendor).
# Le dépôt est trouvé en remontant depuis ce script jusqu'au dossier « Taquin deux visages interpolés ».
#
# --licences-lues est obligatoire : il confirme que vous avez lu MODELES.md, section 3. La plupart de ces poids sont
# réservés à la recherche non commerciale (InsightFace), sans texte de licence (HyperSwap) ou visés par un brevet (FRAN).
# Aucun code téléchargé n'est exécuté ; seuls des fichiers ONNX, un bundle .task MediaPipe, un fichier source Python
# (lu comme texte) et une archive npm sont récupérés.
set -euo pipefail

usage() { sed -n '2,18p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

ACCEPTE=0; GROUPES=()
for a in "$@"; do
  case "$a" in
    --licences-lues) ACCEPTE=1 ;;
    -h|--help) usage 0 ;;
    swap|edition|navigateur) GROUPES+=("$a") ;;
    tout) GROUPES+=(swap edition navigateur) ;;
    *) echo "argument inconnu : $a" >&2; usage 2 ;;
  esac
done
[ ${#GROUPES[@]} -gt 0 ] || usage 2
if [ "$ACCEPTE" -ne 1 ]; then
  echo "Lire d'abord MODELES.md (section 3 : licences), puis relancer avec --licences-lues." >&2
  exit 2
fi

ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPOT="${ETUDES_DEPOT:-}"
if [ -z "$DEPOT" ]; then
  d="$ICI"
  while [ "$d" != "/" ]; do
    if [ -d "$d/Taquin deux visages interpolés" ]; then DEPOT="$d"; break; fi
    d="$(dirname "$d")"
  done
fi
[ -n "$DEPOT" ] || { echo "dépôt introuvable : régler ETUDES_DEPOT ou ETUDES_TRAVAIL" >&2; exit 1; }
TRAVAIL="${ETUDES_TRAVAIL:-$DEPOT/work}"
MODELES="${FACESWAP_MODELS:-$TRAVAIL/modeles}"
FF_SRC="${FACEFUSION_SRC:-$TRAVAIL/sources/facefusion}"
VENDOR="${NAV_VENDOR_RACINE:-$TRAVAIL/navigateur/vendor}"

if command -v sha256sum >/dev/null 2>&1; then sha() { sha256sum "$1" | cut -d' ' -f1; }
else sha() { shasum -a 256 "$1" | cut -d' ' -f1; }; fi

ECHECS=0
# telecharge <url> <fichier destination> <sha256 attendu | -> [souple]
telecharge() {
  local url="$1" dest="$2" attendu="$3" souple="${4:-}"
  mkdir -p "$(dirname "$dest")"
  if [ -s "$dest" ] && { [ "$attendu" = "-" ] || [ "$(sha "$dest")" = "$attendu" ]; }; then
    echo "déjà présent : ${dest#"$TRAVAIL"/}"; return 0
  fi
  echo "téléchargement : $url"
  curl -L -f -S -s --retry 3 -C - -o "$dest.part" "$url" || { echo "ÉCHEC du téléchargement : $url" >&2; ECHECS=$((ECHECS+1)); return 0; }
  mv "$dest.part" "$dest"
  verifie "$dest" "$attendu" "$souple"
}
verifie() {
  local f="$1" attendu="$2" souple="${3:-}" h
  [ "$attendu" = "-" ] && return 0
  h="$(sha "$f")"
  if [ "$h" = "$attendu" ]; then echo "  SHA-256 conforme : ${f#"$TRAVAIL"/}"
  elif [ -n "$souple" ]; then echo "  ATTENTION : empreinte différente de celle de l'étude pour ${f#"$TRAVAIL"/} ($h) ; fichier conservé, vérifier son contenu" >&2
  else echo "  ERREUR : empreinte inattendue pour ${f#"$TRAVAIL"/} ($h) : fichier mis de côté en .rejete" >&2
       mv "$f" "$f.rejete"; ECHECS=$((ECHECS+1)); fi
}
# extrait <membre de l'archive antelopev2> <destination> <sha256>
extrait() {
  local membre="$1" dest="$2" attendu="$3" zip="$MODELES/insightface-antelopev2-zip/antelopev2.zip"
  if [ -s "$dest" ] && [ "$(sha "$dest")" = "$attendu" ]; then echo "déjà présent : ${dest#"$TRAVAIL"/}"; return 0; fi
  [ -s "$zip" ] || { echo "archive antelopev2 absente : extraction de $membre impossible" >&2; ECHECS=$((ECHECS+1)); return 0; }
  mkdir -p "$(dirname "$dest")"
  if unzip -p "$zip" "antelopev2/$membre" > "$dest.part"; then
    mv "$dest.part" "$dest"; verifie "$dest" "$attendu"
  else
    echo "ÉCHEC de l'extraction de $membre" >&2; rm -f "$dest.part"; ECHECS=$((ECHECS+1))
  fi
}

HF=https://huggingface.co/facefusion
antelopev2() {
  telecharge https://github.com/deepinsight/insightface/releases/download/v0.7/antelopev2.zip \
    "$MODELES/insightface-antelopev2-zip/antelopev2.zip" 8e182f14fc6e80b3bfa375b33eb6cff7ee05d8ef7633e738d1c89021dcf0c5c5
}
groupe_swap() {
  telecharge "$HF/models-3.0.0/resolve/main/inswapper_128_fp16.onnx" "$MODELES/inswapper_128_fp16.onnx" c4eccca86ad177586c85c28bf1a64a9d9ed237e283a15818d831f7facfd3f420
  telecharge "$HF/models-3.3.0/resolve/main/hyperswap_1b_256.onnx" "$MODELES/hyperswap_1b_256.onnx" 5124031789c42f71b9558fb71954ef7aedb6da7ed9fac79293e23c61a792a73e
  telecharge "$HF/models-3.0.0/resolve/main/ghost_1_256.onnx" "$MODELES/ghost_1_256.onnx" 4eac28021ae80128e9262080cf0da850e3190e41862650c9e805f9a516b3e924
  telecharge "$HF/models-3.4.0/resolve/main/crossface_ghost.onnx" "$MODELES/crossface_ghost.onnx" 9ec5862d9ff1f723a7380ea89baf87cddec9c56670d4db766702657939284957
  telecharge "$HF/models-3.0.0/resolve/main/arcface_w600k_r50.onnx" "$MODELES/arcface_w600k_r50.onnx" f1f79dc3b0b79a69f94799af1fffebff09fbd78fd96a275fd8f0cbbea23270d1
  telecharge "$HF/models-3.0.0/resolve/main/gfpgan_1.4.onnx" "$MODELES/gfpgan_1.4.onnx" accc4757b26bdb89b32b4d3500d4f79c9dff97c1dd7c7104bf9dcb95e3311385
  antelopev2
  extrait glintr100.onnx "$MODELES/antelopev2/glintr100.onnx" 4ab1d6435d639628a6f3e5008dd4f929edf4c4124b1a7169e1048f9fef534cdf
  extrait scrfd_10g_bnkps.onnx "$MODELES/antelopev2/scrfd_10g_bnkps.onnx" 5838f7fe053675b1c7a08b633df49e7af5495cee0493c7dcf6697200b85b5b91
}
groupe_edition() {
  local E="$MODELES/edit"
  telecharge https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task \
    "$E/face_landmarker.task" 64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff
  telecharge "$HF/models-3.6.0/resolve/main/fran.onnx" "$E/fran.onnx" 725bb979bda169e0469de31d35ded1f6fcca3413440564d375c92c863570933b
  telecharge "$HF/models-3.0.0/resolve/main/live_portrait_feature_extractor.onnx" "$E/live_portrait_feature_extractor.onnx" 980d26afc9af6d1b6c946329df08b89a4a8582c9bb668d9475f5254e69434d15
  telecharge "$HF/models-3.0.0/resolve/main/live_portrait_motion_extractor.onnx" "$E/live_portrait_motion_extractor.onnx" ef4a00ff50d5d864994eeecb226dc3b298e62afacec8fa4fc8b912835ec4b0ab
  telecharge "$HF/models-3.0.0/resolve/main/live_portrait_generator.onnx" "$E/live_portrait_generator.onnx" db9274114fed504226c5921fc736b9558505e68682e7448631aea7b62cb3048a
  telecharge "$HF/models-3.0.0/resolve/main/live_portrait_stitcher.onnx" "$E/live_portrait_stitcher.onnx" c6683427edf3e0c3a86e61b1dea1e6dad56c557f5e711fec93966cfb34fd5f87
  telecharge "$HF/models-3.0.0/resolve/main/live_portrait_eye_retargeter.onnx" "$E/live_portrait_eye_retargeter.onnx" 13cf8b06f0a314e6e65b4a47fea5ce270edb79cd54359c4d273f2c139820276b
  telecharge "$HF/models-3.0.0/resolve/main/live_portrait_lip_retargeter.onnx" "$E/live_portrait_lip_retargeter.onnx" 0f5b76344d0bfbb44c8a0b1ec57a4a7c36fd38db530338777a48c4a33a02d71f
  telecharge "$HF/models-3.0.0/resolve/main/fairface.onnx" "$E/fairface.onnx" b176b1e4b0739496e7943af7ba4ff306271fecf837bca5ec5d9a48201959db37
  antelopev2
  extrait genderage.onnx "$E/eval/genderage.onnx" 4fde69b1c810857b88c64a335084f1c3fe8f01246c9a191b48c7bb756d6652fb
  # Fichier source de FaceFusion (bornes EXPRESSION_MIN / EXPRESSION_MAX), lu comme texte, jamais exécuté.
  telecharge https://raw.githubusercontent.com/facefusion/facefusion/master/facefusion/processors/live_portrait.py \
    "$FF_SRC/facefusion/processors/live_portrait.py" 4e84dd61d7a44924709fee8f69610ae43a08c21c5688aaa1a04740d6a9369204 souple
}
groupe_navigateur() {
  local tgz="$VENDOR/pack/onnxruntime-web-1.31.1.tgz" dest="$VENDOR/onnxruntime-web-1.31.1"
  telecharge https://registry.npmjs.org/onnxruntime-web/-/onnxruntime-web-1.31.1.tgz "$tgz" bdccdb9fbb9ab537247c0c734e9b1d2b1b338b4f2a09faa58f0dc1cfa27c312c
  if [ -s "$tgz" ] && [ ! -d "$dest/dist" ]; then
    mkdir -p "$dest" && tar -xzf "$tgz" -C "$dest" --strip-components=1 && echo "  extrait dans ${dest#"$TRAVAIL"/} (aucun script npm exécuté)"
  fi
}

for g in "${GROUPES[@]}"; do "groupe_$g"; done
echo
if [ "$ECHECS" -eq 0 ]; then echo "Terminé. Modèles : $MODELES"; else echo "Terminé avec $ECHECS problème(s) : voir les messages ci-dessus." >&2; exit 1; fi
