#!/bin/bash
# Configure Google Drive pour VOHRA (une seule fois).
set -e
cd "$(dirname "$0")"
RCLONE="./bin/rclone"

if [ ! -x "$RCLONE" ]; then
  echo "rclone manquant. Relance l'installation depuis Cursor."
  exit 1
fi

if "$RCLONE" listremotes 2>/dev/null | grep -q '^gdrive:$'; then
  echo "Google Drive deja configure (remote: gdrive)."
  "$RCLONE" about gdrive: 2>/dev/null && exit 0
fi

echo ""
echo "=== Configuration Google Drive (VOHRA) ==="
echo "Une fenetre navigateur va s'ouvrir pour te connecter a Google."
echo "Autorise l'acces, puis reviens ici."
echo ""

"$RCLONE" config create gdrive drive scope drive

echo ""
echo "Test de connexion..."
"$RCLONE" about gdrive:
echo ""
echo "OK — les videos iront dans Mon Drive / VOHRA_clips"
