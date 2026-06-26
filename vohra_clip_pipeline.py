#!/usr/bin/env python3
# =============================================================================
# VOHRA — PIPELINE DE MONTAGE AUTO CALE SUR LE BEAT (+ upload Google Drive)
# =============================================================================
#
# Ce que fait ce script :
#   - Analyse ta musique et detecte les beats (librosa).
#   - Construit une video verticale 9:16 ou les coupes tombent sur les beats.
#   - Le PREMIER plan vient TOUJOURS de tes rushs perso (jamais Pexels).
#   - Les plans suivants = melange aleatoire de tes rushs + clips Pexels.
#   - Chaque execution = un ordre / une selection DIFFERENTS (anti-repetition).
#   - Alternance plans serres / larges pour eviter les enchainements moches.
#   - Meme gradation de couleur sur tous les plans (unite visuelle).
#   - Export final en 1080x1920, audio cale.
#   - (Option) Envoie automatiquement la video finale dans un dossier Google Drive.
#
#   >>> Lis le fichier README.md pour l'installation complete. <<<
#
# UTILISATION :
#   python vohra_clip_pipeline.py
#   -> genere UNE video dans ./output (et l'envoie sur Drive si active).
#   Relance la commande autant de fois que tu veux : chaque video sera differente.
#   (Tu ajouteras le TEXTE d'accroche toi-meme dans CapCut avant de poster.)
# =============================================================================

import os
import random
import json
import hashlib
import subprocess
import requests
import numpy as np
import librosa
from PIL import Image
if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.LANCZOS
from moviepy.editor import (
    VideoFileClip, concatenate_videoclips, AudioFileClip, vfx
)

# =============================================================================
# CONFIGURATION — A ADAPTER
# =============================================================================

PEXELS_API_KEY = "2dyktv8m9LzS65edpo3lyU3PI5kjNzfVu0SanzLfi79Gbo0i1JZQOQJA"   # gratuite : https://www.pexels.com/api/

# Dossiers (deja crees dans cette structure)
BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
RUSHES_DIR   = os.path.join(BASE_DIR, "rushes")        # tes clips perso (.mp4)
MUSIC_DIR    = os.path.join(BASE_DIR, "music")
PEXELS_DIR   = os.path.join(BASE_DIR, "pexels_cache")
OUTPUT_DIR   = os.path.join(BASE_DIR, "output")
HISTORY_FILE = os.path.join(BASE_DIR, ".montage_history.json")

# Ta piste audio : mets UN seul fichier dans ./music, il sera detecte tout seul.
MUSIC_PATH   = None   # auto-detecte ; ou mets un chemin precis ici.

# --- GOOGLE DRIVE (via rclone — voir README) ---
UPLOAD_TO_DRIVE = True            # mets False pour desactiver
RCLONE_REMOTE   = "gdrive"        # le nom du remote configure avec `rclone config`
DRIVE_FOLDER    = "VOHRA_clips"   # dossier de destination dans ton Drive
RCLONE_BIN      = os.path.join(BASE_DIR, "bin", "rclone")  # binaire local si pas dans PATH

# Format final (vertical Reels/TikTok)
W, H = 1080, 1920
FPS  = 30

TARGET_DURATION = None     # None = toute la musique. Ex: 22 pour un extrait court.
BEATS_PER_SHOT  = 4        # 1 = nerveux, 2 = rythme moyen, 4 = plus pose.
PEXELS_CLIPS_TO_FETCH = 16  # minimum Pexels dispo (auto-augmente selon nb de plans)
PEXELS_FRESH_PER_RUN  = 10  # nouveaux clips Pexels telecharges a chaque run

# Gradation — look "300" / Hans Zimmer : sombre, bronze, contrasté
COLOR_R, COLOR_G, COLOR_B = 1.14, 0.98, 0.76
COLOR_LUM = 0.88
COLOR_CONTRAST = 1.10   # >1 = plus de punch ciné

# =============================================================================
# MOTS-CLES PEXELS — dark / antique / epique (300, Gladiator, Hans Zimmer...)
# =============================================================================

PEXELS_KEYWORDS = [
    # Antiquité — temples, ruines, pierre
    "ancient greek ruins storm cinematic", "parthenon dramatic dark sky",
    "ancient temple columns fog epic", "greek ruins sunset dramatic aerial",
    "roman colosseum cinematic moody", "ancient amphitheater dark dramatic",
    "acropolis athens storm clouds epic", "pantheon rome dramatic cinematic",
    "ancient stone ruins mist dark", "ancient gate pillars fog epic",
    "ancient civilization ruins aerial dark", "old temple ruins dramatic light",
    "ancient pillar architecture storm sky", "archaeological ruins cinematic dark",
    # Desert / sable / poussière — énergie 300
    "epic desert sand storm cinematic dark", "dark sand dunes wind dramatic aerial",
    "desert dust storm slow motion epic", "ancient desert landscape moody cinematic",
    "epic sand particles sunlight dark", "dramatic desert horizon storm clouds",
    "ancient battlefield fog dust cinematic", "war fog dust epic slow motion dark",
    # Ciel — sombre, orage, rouge sang
    "dark storm clouds epic cinematic", "dramatic thunderstorm ancient landscape",
    "epic blood red sunset clouds dark", "moody sky lightning horizon cinematic",
    "dark dramatic clouds timelapse epic", "stormy sky ancient ruins cinematic",
    "cinematic fog rolling dark mountains", "volumetric light dark storm rays",
    # Forteresses / médiéval-antique
    "dark medieval castle storm cinematic", "ancient fortress cliff fog epic",
    "dramatic castle ruins moody aerial", "dark stone fortress cinematic drone",
    "ancient wall ruins dramatic fog", "medieval fortress dark storm clouds",
    # Feu / torches / nuit rituelle
    "torch flame dark ancient cinematic", "bonfire night embers dramatic epic",
    "fire sparks slow motion dark moody", "cinematic torches cave ancient dark",
    "campfire dark night dramatic smoke", "flame torch stone wall cinematic",
    # Mer / falaises — dark epic
    "dark stormy sea cliffs epic aerial", "dramatic ocean waves rocks storm cinematic",
    "moody ocean cliff ancient epic", "dark coastline storm waves slow motion",
    # Montagnes / canyons — sombre
    "dark epic mountain storm cinematic", "dramatic canyon fog moody aerial",
    "ancient valley fog dark epic drone", "moody mountains clouds dramatic cinematic",
    "volcanic landscape dark epic aerial", "black sand beach storm dramatic cinematic",
    # Forêt sombre / mystique antique
    "dark ancient forest fog cinematic", "moody woodland mist dramatic epic",
    "dark pine forest storm cinematic", "ancient trees fog dramatic slow motion",
    # Silhouettes / vivant — épique sombre
    "warrior silhouette sunset epic dark", "horse rider silhouette dramatic fog epic",
    "eagle flying storm clouds cinematic dark", "raven dark sky dramatic cinematic",
    "wolf fog dark landscape epic moody",
    # Textures antique
    "ancient bronze metal dark cinematic", "old stone texture dramatic light",
    "ancient mosaic dark moody", "weathered stone ruins close cinematic",
    # Drone — révélation épique sombre
    "epic dark landscape drone cinematic reveal", "dramatic aerial ancient ruins fog",
    "cinematic drone desert storm epic", "dark aerial mountains fog dramatic",
]

# =============================================================================
# OUTILS
# =============================================================================

def find_music():
    if MUSIC_PATH:
        return MUSIC_PATH
    exts = (".mp3", ".wav", ".m4a", ".flac", ".aac")
    files = [f for f in os.listdir(MUSIC_DIR) if f.lower().endswith(exts)]
    if not files:
        raise SystemExit(f"ERREUR : mets ta musique (mp3/wav) dans {MUSIC_DIR}")
    return os.path.join(MUSIC_DIR, sorted(files)[0])

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE) as f:
                return json.load(f)
        except Exception:
            return {"signatures": [], "pexels_used": []}
    return {"signatures": [], "pexels_used": []}

def save_history(hist):
    with open(HISTORY_FILE, "w") as f:
        json.dump(hist, f, indent=2)

def signature(shot_paths):
    key = "|".join(os.path.basename(p) for p in shot_paths)
    return hashlib.md5(key.encode()).hexdigest()

# =============================================================================
# 1. BEATS
# =============================================================================

def detect_beats(music_path):
    print("Analyse de la musique (detection des beats)...")
    y, sr = librosa.load(music_path)
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)
    print(f"  BPM detecte : {float(tempo):.1f} | {len(beat_times)} beats")
    return list(beat_times), float(tempo)

def build_cut_points(beat_times, beats_per_shot, target_duration):
    cuts = beat_times[::beats_per_shot]
    if target_duration:
        cuts = [t for t in cuts if t <= target_duration]
        if not cuts or cuts[-1] < target_duration:
            cuts.append(min(target_duration, beat_times[-1]))
    elif not cuts or cuts[-1] < beat_times[-1]:
        cuts.append(beat_times[-1])
    return [(cuts[i], cuts[i + 1]) for i in range(len(cuts) - 1)]

# =============================================================================
# 2. PEXELS
# =============================================================================

def list_pexels_cache():
    if not os.path.isdir(PEXELS_DIR):
        return []
    exts = (".mp4", ".mov", ".webm")
    return [os.path.join(PEXELS_DIR, f) for f in os.listdir(PEXELS_DIR)
            if f.lower().endswith(exts)]

def fetch_pexels_clips(n_clips, min_fresh=None):
    if PEXELS_API_KEY.startswith("COLLE_TA_CLE"):
        print("  [!] Pas de cle Pexels -> uniquement tes rushs.")
        return []
    min_fresh = PEXELS_FRESH_PER_RUN if min_fresh is None else min_fresh
    headers = {"Authorization": PEXELS_API_KEY}
    downloaded = list(dict.fromkeys(list_pexels_cache()))
    fresh_count = 0
    keywords = list(PEXELS_KEYWORDS)
    random.shuffle(keywords)
    for kw in keywords:
        if len(downloaded) >= n_clips and fresh_count >= min_fresh:
            break
        try:
            page = random.randint(1, 10)
            r = requests.get(
                "https://api.pexels.com/videos/search",
                headers=headers,
                params={"query": kw, "orientation": "portrait",
                        "per_page": 15, "page": page, "size": "medium"},
                timeout=20,
            )
            if r.status_code != 200:
                continue
            videos = r.json().get("videos", [])
            random.shuffle(videos)
            for v in videos:
                if len(downloaded) >= n_clips and fresh_count >= min_fresh:
                    break
                fname = os.path.join(PEXELS_DIR, f"pexels_{v['id']}.mp4")
                if fname in downloaded:
                    continue
                files = sorted(
                    [f for f in v["video_files"] if f.get("height")],
                    key=lambda f: abs((f.get("height") or 0) - 1920),
                )
                if not files:
                    continue
                is_new = not os.path.exists(fname)
                if is_new:
                    data = requests.get(files[0]["link"], timeout=60).content
                    with open(fname, "wb") as f:
                        f.write(data)
                    fresh_count += 1
                    print(f"  Pexels NEW '{kw}' p.{page} -> {os.path.basename(fname)}")
                downloaded.append(fname)
        except Exception as e:
            print(f"  (skip '{kw}': {e})")
    print(f"  Pexels : {len(downloaded)} dispo (+{fresh_count} nouveaux)")
    return downloaded

# =============================================================================
# 3. PLANS
# =============================================================================

def list_rushes():
    exts = (".mp4", ".mov", ".m4v", ".webm")
    return [os.path.join(RUSHES_DIR, f) for f in os.listdir(RUSHES_DIR)
            if f.lower().endswith(exts)]

def is_tight_shot(path):
    name = os.path.basename(path).lower()
    if any(k in name for k in ["close", "closeup", "gros", "visage", "tight", "portrait"]):
        return True
    if any(k in name for k in ["wide", "large", "drone", "aerial", "paysage", "landscape"]):
        return False
    return None

def make_shot(path, duration):
    clip = VideoFileClip(path)
    if clip.duration < duration:
        n = int(duration / clip.duration) + 1
        clip = concatenate_videoclips([clip] * n)
    max_start = max(0, clip.duration - duration)
    start = random.uniform(0, max_start) if max_start > 0 else 0
    clip = clip.subclip(start, start + duration)

    cw, ch = clip.size
    target_ratio = W / H
    ratio = cw / ch
    if ratio > target_ratio:
        new_w = int(ch * target_ratio)
        x1 = (cw - new_w) // 2
        clip = clip.crop(x1=x1, x2=x1 + new_w)
    else:
        new_h = int(cw / target_ratio)
        y1 = (ch - new_h) // 2
        clip = clip.crop(y1=y1, y2=y1 + new_h)
    clip = clip.resize((W, H))

    clip = clip.fx(vfx.colorx, COLOR_LUM)
    def grade(frame):
        f = frame.astype(np.float32)
        f[..., 0] *= COLOR_R
        f[..., 1] *= COLOR_G
        f[..., 2] *= COLOR_B
        f = np.clip(f, 0, 255)
        f = (f - 128.0) * COLOR_CONTRAST + 122.0
        return np.clip(f, 0, 255).astype(np.uint8)
    clip = clip.fl_image(grade)
    return clip.set_fps(FPS)

# =============================================================================
# 4. SEQUENCE
# =============================================================================

def _pick_best(candidates, last_tight, avoid=None):
    """Choisit un plan en respectant l'alternance serre/large si possible."""
    if avoid:
        candidates = [c for c in candidates if c != avoid]
    if not candidates:
        return None
    random.shuffle(candidates)
    for c in candidates:
        t = is_tight_shot(c)
        if last_tight is None or t is None or t != last_tight:
            return c
    return random.choice(candidates)

def choose_sequence(rushes, pexels, n_shots, recent_pexels=None):
    if not rushes:
        raise SystemExit("ERREUR : aucun rush perso dans " + RUSHES_DIR)

    recent_pexels = set(recent_pexels or [])
    rushes = list(rushes)
    pexels = list(pexels)
    random.shuffle(rushes)
    random.shuffle(pexels)

    sequence = []
    used = set()
    last_tight = None

    def unused(pool):
        return [p for p in pool if p not in used]

    def _order_pexels(cands):
        fresh = [p for p in cands if p not in recent_pexels]
        stale = [p for p in cands if p in recent_pexels]
        random.shuffle(fresh)
        random.shuffle(stale)
        return fresh + stale

    def pick_from_pool(pool, allow_reuse=False, pexels_priority=False):
        nonlocal last_tight
        avoid = sequence[-1] if sequence else None
        cands = unused(pool)
        if pexels_priority and cands:
            ordered = _order_pexels(cands)
            pick = None
            for c in ordered:
                t = is_tight_shot(c)
                if c == avoid:
                    continue
                if last_tight is None or t is None or t != last_tight:
                    pick = c
                    break
            pick = pick or (random.choice([c for c in ordered if c != avoid] or ordered))
        elif cands:
            pick = _pick_best(cands, last_tight, avoid)
        elif allow_reuse:
            reuse = [p for p in pool if p != avoid] or list(pool)
            if pexels_priority:
                reuse = _order_pexels(reuse)
                pick = reuse[0] if reuse else random.choice(pool)
            else:
                pick = _pick_best(reuse, last_tight)
        else:
            return None
        if pick:
            used.add(pick)
            last_tight = is_tight_shot(pick)
        return pick

    for i in range(n_shots):
        if i == 0:
            pick = pick_from_pool(rushes, allow_reuse=True)
        elif i % 2 == 1 and pexels:
            pick = pick_from_pool(pexels, pexels_priority=True) or pick_from_pool(rushes)
            if pick is None:
                pick = (pick_from_pool(pexels, allow_reuse=True, pexels_priority=True)
                        or pick_from_pool(rushes, allow_reuse=True))
        else:
            pick = pick_from_pool(rushes) or pick_from_pool(pexels, pexels_priority=True)
            if pick is None:
                pick = (pick_from_pool(rushes, allow_reuse=True)
                        or pick_from_pool(pexels, allow_reuse=True, pexels_priority=True))
        sequence.append(pick)

    return sequence

def _rclone_cmd():
    """rclone du PATH, sinon binaire local ./bin/rclone."""
    if os.path.isfile(RCLONE_BIN) and os.access(RCLONE_BIN, os.X_OK):
        return RCLONE_BIN
    return "rclone"

# =============================================================================
# 5. GOOGLE DRIVE (rclone)
# =============================================================================

def upload_to_drive(path):
    if not UPLOAD_TO_DRIVE:
        return
    rclone = _rclone_cmd()
    try:
        subprocess.run([rclone, "version"], capture_output=True, check=True)
    except Exception:
        print("  [Drive] rclone non installe ou non configure -> upload ignore.")
        print("          Lance : ./setup_drive.sh")
        return
    dest = f"{RCLONE_REMOTE}:{DRIVE_FOLDER}"
    print(f"  [Drive] envoi vers {dest} ...")
    try:
        subprocess.run([rclone, "copy", path, dest, "--progress"], check=True)
        print("  [Drive] OK, video envoyee sur Google Drive.")
    except subprocess.CalledProcessError as e:
        print(f"  [Drive] echec de l'upload : {e}")

# =============================================================================
# 6. MONTAGE
# =============================================================================

def build_video():
    music_path = find_music()
    hist = load_history()

    beat_times, bpm = detect_beats(music_path)
    segments = build_cut_points(beat_times, BEATS_PER_SHOT, TARGET_DURATION)
    if not segments:
        raise SystemExit("Pas assez de beats detectes.")
    n_shots = len(segments)
    print(f"Nombre de plans : {n_shots}")

    rushes = list_rushes()
    pexels_needed = max(PEXELS_CLIPS_TO_FETCH, (n_shots + 1) // 2)
    pexels = fetch_pexels_clips(pexels_needed)
    recent_pexels = set(hist.get("pexels_used", []))

    sequence = None
    for _ in range(30):
        seq = choose_sequence(rushes, pexels, n_shots, recent_pexels=recent_pexels)
        if signature(seq) not in hist["signatures"]:
            sequence = seq
            break
    if sequence is None:
        sequence = choose_sequence(rushes, pexels, n_shots, recent_pexels=recent_pexels)

    print("Sequence :")
    for i, (p, (s, e)) in enumerate(zip(sequence, segments)):
        tag = "RUSH" if p in rushes else "pexels"
        print(f"  {i+1:02d} [{tag}] {os.path.basename(p)}  ({e-s:.2f}s)")

    clips = []
    for path, (s, e) in zip(sequence, segments):
        try:
            clips.append(make_shot(path, e - s))
        except Exception as ex:
            print(f"  (probleme {os.path.basename(path)}: {ex}) -> secours")
            used_in_seq = {p for p, _ in zip(sequence, segments)[:len(clips)]}
            fallback = [r for r in rushes if r not in used_in_seq] or rushes
            clips.append(make_shot(random.choice(fallback), e - s))

    video = concatenate_videoclips(clips, method="compose")
    audio = AudioFileClip(music_path).subclip(0, video.duration)
    video = video.set_audio(audio)

    idx = len([f for f in os.listdir(OUTPUT_DIR) if f.endswith(".mp4")]) + 1
    out_path = os.path.join(OUTPUT_DIR, f"vohra_clip_{idx:03d}.mp4")
    print(f"Export -> {out_path}")
    video.write_videofile(
        out_path, fps=FPS, codec="libx264", audio_codec="aac",
        threads=4, preset="medium"
    )

    hist["signatures"].append(signature(sequence))
    used_pex = [os.path.basename(p) for p in sequence if p in pexels]
    hist.setdefault("pexels_used", []).extend(used_pex)
    hist["pexels_used"] = hist["pexels_used"][-200:]
    save_history(hist)

    upload_to_drive(out_path)

    print("\nTERMINE. Ajoute ton texte d'accroche dans CapCut avant de poster.")
    return out_path


if __name__ == "__main__":
    build_video()
