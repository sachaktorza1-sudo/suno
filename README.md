# VOHRA — Pipeline de montage auto (calé sur le beat) + Google Drive

Génère des vidéos verticales (9:16) montées automatiquement sur le beat de ta musique,
à partir de tes rushs perso + des clips Pexels. Chaque vidéo est différente.
Le 1er plan est toujours un de tes rushs. Upload auto vers Google Drive en option.

---

## STRUCTURE DES DOSSIERS

```
VOHRA_PIPELINE/
├── vohra_clip_pipeline.py   ← le script
├── README.md                ← ce fichier
├── requirements.txt
├── rushes/                  ← METS TES CLIPS PERSO ICI (.mp4 / .mov)
├── music/                   ← METS TA MUSIQUE ICI (1 seul fichier .mp3 / .wav)
├── pexels_cache/            ← (auto) clips Pexels téléchargés
└── output/                  ← (auto) tes vidéos finales
```

---

## INSTALLATION (à faire une seule fois)

### 1. Ouvre ce dossier dans Cursor
Fichier → Ouvrir le dossier → choisis `VOHRA_PIPELINE`.

### 2. Installe Python et ffmpeg
- **ffmpeg** (obligatoire) :
  - Mac : `brew install ffmpeg`
  - Windows : télécharge sur https://ffmpeg.org puis ajoute-le au PATH
    (ou `winget install ffmpeg`)
- **Les bibliothèques Python** (dans le terminal de Cursor) :
  ```
  pip install -r requirements.txt
  ```

### 3. Mets ta clé Pexels (gratuite)
- Crée un compte sur https://www.pexels.com/api/ → copie ta clé API.
- Ouvre `vohra_clip_pipeline.py`, remplace `COLLE_TA_CLE_PEXELS_ICI` par ta clé.
  (Si tu ne mets pas de clé, le script marche quand même avec tes seuls rushs.)

### 4. Remplis les dossiers
- Tes clips de la modèle → `rushes/`
- Ta musique (1 fichier) → `music/`

---

## UTILISATION

Dans le terminal de Cursor :
```
python vohra_clip_pipeline.py
```
→ une vidéo apparaît dans `output/` (et sur Google Drive si activé).
Relance la commande autant de fois que tu veux : chaque vidéo est différente.

Pour en faire 10 d'un coup (Mac/Linux) :
```
for i in $(seq 1 10); do python vohra_clip_pipeline.py; done
```
Windows (PowerShell) :
```
for ($i=1; $i -le 10; $i++) { python vohra_clip_pipeline.py }
```

👉 Ensuite tu ajoutes ton **texte d'accroche dans CapCut** avant de poster.

---

## GOOGLE DRIVE (upload automatique)

Le script envoie chaque vidéo dans un dossier Drive via **rclone** (gratuit, simple).

### Installer rclone
- Mac : `brew install rclone`
- Windows : `winget install Rclone.Rclone` (ou https://rclone.org/downloads/)

### Connecter ton Google Drive (une seule fois)
Dans le terminal :
```
rclone config
```
Puis suis le guide :
1. `n` (new remote)
2. nom : tape **gdrive** (doit correspondre à `RCLONE_REMOTE` dans le script)
3. storage : tape le numéro de **Google Drive** (cherche "drive" dans la liste)
4. client_id / client_secret : laisse vide (Entrée)
5. scope : choisis **1** (accès complet) ou **drive.file**
6. "Edit advanced config?" → `n`
7. "Use auto config?" → `y` (ça ouvre ton navigateur pour te connecter à Google)
8. connecte-toi, autorise, reviens au terminal
9. "team drive?" → `n`
10. `y` pour valider, puis `q` pour quitter

### Activer / désactiver l'upload
Dans `vohra_clip_pipeline.py`, en haut :
```python
UPLOAD_TO_DRIVE = True            # False pour désactiver
RCLONE_REMOTE   = "gdrive"        # doit matcher le nom choisi dans rclone config
DRIVE_FOLDER    = "VOHRA_clips"   # créé automatiquement dans ton Drive
```
Les vidéos arrivent dans **Mon Drive / VOHRA_clips**.

> Si rclone n'est pas installé/configuré, le script l'ignore et garde juste
> la vidéo en local dans `output/`. Aucun blocage.

---

## RÉGLAGES (en haut du script)

| Réglage | Rôle | Défaut |
|---|---|---|
| `TARGET_DURATION` | durée de la vidéo (s) | 22 |
| `BEATS_PER_SHOT` | 1 = nerveux, 2 = posé | 2 |
| `PEXELS_CLIPS_TO_FETCH` | clips Pexels frais / run | 8 |
| `COLOR_R/G/B`, `COLOR_LUM` | gradation couleur (look doré) | léger chaud |
| `W, H` | format (vertical) | 1080×1920 |

### Astuce alternance serré / large
Nomme tes rushs avec un mot-clé pour que le script alterne intelligemment :
- gros plans → `..._closeup.mp4`, `..._gros.mp4`, `..._portrait.mp4`
- plans larges → `..._wide.mp4`, `..._drone.mp4`, `..._paysage.mp4`

---

## EN CAS D'ERREUR
Copie le message d'erreur dans le chat de Cursor, il corrigera.
Les soucis fréquents :
- `ffmpeg not found` → ffmpeg pas installé / pas dans le PATH.
- erreur moviepy → `pip install "moviepy==1.0.3"`.
- rien dans `rushes/` ou `music/` → remplis les dossiers.
