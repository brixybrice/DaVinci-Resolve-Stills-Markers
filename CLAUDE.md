# CLAUDE.md — DaVinci Resolve Stills Markers

## Ce que fait ce plugin

Script Python pour DaVinci Resolve (Workflow Integration Plugin) qui :
- Grab des stills depuis les markers d'une timeline ou des clips (toutes les couleurs ou quelques-unes, un seul reel, In/Out)
- Range chaque couleur de marqueur dans le sous-dossier choisi
- Exporte les stills sur disque avec renommage, resize, burnins, crop, tag couleur sRGB
- Génère des JSON de métadonnées pour chaque marker/still
- Exporte les markers en EDL
- Déplace/renomme les markers

## Architecture des fichiers

```
Stills_Markers_python.py          ← script principal (~3970 lignes)
Stills_Marker_python_settings/
  settings.json                   ← settings persistés entre les runs
  burnin_web_settings.json        ← config burnin générée par le serveur web
  server_save_burnin_json.py      ← serveur HTTP pour l'UI burnin web
  icc/
    ITU-RBT709ReferenceDisplay.icc            ← profil source (Rec.709 Reference Display)
    sRGB_v4_ICC_preference_displayclass.icc   ← profil destination (sRGB v4 preference, display class)
  burnin_ui/
    index.html / app.js / styles.css  ← UI web pour configurer les burnins
    examples/Resolve_plugin_Window.png ← capture de la fenêtre, affichée dans le README
tests/                            ← tests sans Resolve (python3 tests/<fichier>.py)
  test_full_run.py                ← script entier, fenêtre comprise, avec un faux Resolve
  test_limit_to_reel.py / test_grab_still_checked.py
```

## Structure du script principal

| Plage approx. | Contenu |
|---|---|
| 76–168 | Classe SMPTE (timecode converter) |
| 179–265 | Settings (`load_settings_from_json` / `save_settings_to_json`), `load_burnin_web_settings` |
| 267–335 | `change_page` / `restore_page` / timecode helpers |
| 337–460 | `create_new_filename`, `resize_image`, `fit_image_into_black_canvas` |
| 461–570 | **`apply_srgb_icc_tag`** (voir section dédiée), `apply_naming_template` |
| 572–720 | Fonctions de crop : vertical 9:16, open gate, native ratio |
| 722–877 | Helpers timeline : markers, reels, `delete_timeline_marker`, résolution |
| 879–952 | `stills`, `markers_dict`, **`dict_settings`** (valeurs par défaut) |
| 954–1745 | `export_markers_to_edl`, burnins dont `burnin_from_web_json` |
| 1746–1878 | `show_alert`, export disque, `grab_still_checked` |
| 2000–2105 | Exports partiels et dossiers (`carry_over_entries`, `chosen_colors`, `still_folder`), metadata |
| 2107–2996 | **`create_window`** — UI complète (dispatcher Fusion) |
| 2997–3100 | Init Resolve : project, gallery, timeline, markers, `select_markers`, ouverture de la fenêtre |
| 3101–3630 | **Boucle principale** : grab, metadata, export, crop, burnin, resize, tag sRGB, rename |
| 3631–3965 | Post-boucle : rename markers, move markers, EDL, JSON, ImageOptim, DRX cleanup, Finder |

## UI — layout actuel (638 × 567 px, + 28 px par couleur ajoutée)

```
[MarkerSource combo 190px] [Reel] [Reel combo] [Restrict to In/Out]
[Color] [combo] [nb de stills] [Sub folder] [input] [+]
  └─ une ligne par couleur ajoutée, avec [−]
[InfoLabel : total]
────────────────────────────────────────────────────────────
[Rename with metadata] [Style] [EU/US combo]
  └─ [parse Shot from Scene] [Scene separator] [input]
────────────────────────────────────────────────────────────
[Export EDL markers] [Rename markers] [Move to clips] [Move to timeline]
────────────────────────────────────────────────────────────
[Skip still grab] [Use active album] [Export grabbed stills] [Format combo]
  └─ ExportSettings (enabled si export=True) :
       [path LineEdit] [Browse]
       [Create Folder with timeline name]
       [Create sub folder:] [input] [Append timeline name] [sep.] [input]
       [Replace stills] [Resize stills in %] [input] [%] [Remove DRX files] [compress combo]
────────────────────────────────────────────────────────────
[Burnins] [Tag sRGB (Rec.709 match)] [Fit to FHD canvas] [Framelines Crop]
────────────────────────────────────────────────────────────
[Open destination folder]
                              [Cancel] [Start]
```

**Piège Fusion** : un `LineEdit` en `Weight: 0` ne reçoit que ~17 px dans la ligne, même avec un `MinimumSize` ; il déborde sous l'élément suivant. Lui donner `Weight: 1`, ou le mettre en fin de ligne suivi d'un `HGap` qui compense.

## Clés de dict_settings (toutes persistées dans settings.json)

```python
markers                         # "Any" ou nom de la première couleur
export                          # bool — exporter les stills sur disque
export_to                       # str — chemin de base
format                          # "jpg"|"png"|"tif"|"dpx"|...
resize_stills / resize_percentage
rename_with_meta
restrict_to_in_out
remove_drx
create_export_folder_timeline_name   # crée un dossier nommé par la timeline SUR DISQUE
create_sub_folder / sub_folder_name
marker_folder                   # sous-dossier de la couleur "markers" ("" = dossier principal)
extra_colors                    # [[couleur, sous-dossier], …] couleurs exportées en plus
sub_folder_append_timeline_name # ajoute <sep><timeline> au nom du sous-dossier (Stills -> Stills_MyTimeline)
sub_folder_separator            # "_" par défaut, utilisé tel quel (espaces compris)
open_gate_crop                  # "Framelines Crop" checkbox
compress / compress_mode        # "none"|"background"|"app" (ImageOptim)
marker_source                   # "timeline"|"clip"|"both"
export_edl_markers
rename_timeline_markers
move_markers_to_clips / move_markers_to_timeline
rename_format_style / rename_fallback_shot_from_scene / rename_scene_shot_separator
burnin / fit_to_1920_canvas
tag_srgb                        # "Tag sRGB (Rec.709 match)" checkbox — voir section dédiée
open_destination_folder
replace_stills
skip_grab                       # ne grab pas, exécute seulement JSON/EDL/rename
use_active_gallery_album        # utilise l'album gallery actif au lieu de créer/trouver un album au nom de la timeline
```

## Points importants et comportements non-évidents

### Gallery album
- Par défaut, le script cherche ou crée un album Resolve nommé d'après la timeline.
- `use_active_gallery_album=True` → utilise l'album courant, aucun album créé.
- La création de l'album est **différée** au clic Start pour éviter les albums orphelins.
- `GrabStill()` nécessite que le panneau Gallery soit visible dans la page Color (pas LUT, pas Media Pool). Si ça échoue, une alerte guide l'utilisateur.
- L'API Resolve n'expose pas de méthode pour switcher les panneaux internes de la page Color → on tente `gallery.SetCurrentStillAlbum()` avant la boucle et on affiche une alerte explicite si `GrabStill()` retourne `False`.

### Stills dupliqués (viewer en retard)
- Sur média lourd, `GrabStill()` juste après `SetCurrentTimecode()` capturait l'image encore affichée (marker précédent).
- `grab_still_checked()` : attend que `GetCurrentTimecode()` == TC du marker + 0.3 s, exporte le still dans un dossier temp, compare une miniature 64x36 RGB au still précédent. Identique → `DeleteStills`, passage par l'image voisine (`nudge_tc`, sinon Resolve peut ne pas redessiner un TC où il est déjà), retour, re-grab après 0.5 / 1.5 s. Toujours identique → gardé et listé dans une alerte en fin de run (15 TC max, le reste en console). Durée totale des grabs affichée en console : `[dupe_check] N stills grabbed and checked in …`.
- Test sans Resolve : `python3 tests/test_grab_still_checked.py`.

### Plusieurs couleurs, sous-dossiers libres
- Une ligne par couleur ; « + » propose la couleur suivante qui a des marqueurs, avec son nom comme sous-dossier (suit la couleur tant que le nom n'est pas modifié). Vide = dossier principal. « Any » ignore les lignes ajoutées.
- Fusion ne permet pas d'agrandir une fenêtre ouverte de façon sûre : « + » / « − » la ferment et la rouvrent (`window_state`, boucle `while` autour de `create_window`, un ID par fenêtre). Les réglages passent par `read_settings()`.
- `chosen_colors()` → `{couleur: sous-dossier}`, vide = toutes. `still_folder()` : dossier d'une still. Sans « Export grabbed stills », tout reste dans le dossier principal.
- Chaque dossier a son `_stills_metadata.json` (ses stills seulement) et son `_clips.json` (liste complète ; Stills Manager dédoublonne). L'EDL reste unique, dans le dossier principal.
- Test du script entier, fenêtre comprise, avec un faux Resolve : `python3 tests/test_full_run.py`.

### Reel (menu « Reel »)
- `clip_reel()` : "Reel Number", sinon rouleau lu dans le nom du clip, sinon "Reel Name". `reel_ranges` = clips de toutes les pistes, piste du haut d'abord (clip visible).
- Menu : All reels / Current (sous la tête de lecture à l'ouverture) / tous les reels dans l'ordre de la timeline. Jamais enregistré : `settings["limit_to_reel"]` est posé après la sauvegarde, pour la session en cours seulement.
- `select_markers()` : seule source des marqueurs à traiter (compteur de la fenêtre et export). `partial_run` (In/Out ou reel) : entrées JSON et marqueurs hors plage conservés.
- Test sans Resolve : `python3 tests/test_limit_to_reel.py`.

### skip_grab + relink JSON
- Quand `skip_grab=True`, aucun still n'est grabé, mais les métadonnées sont collectées pour chaque frame de marker.
- Le relink cherche les stills existants dans `output_path` par nom : d'abord via le template `still_naming` (burnin web settings), puis via le label `rename_with_meta`.
- `exported_filename` dans le JSON est peuplé si un fichier correspondant est trouvé. Le nom déjà enregistré pour ce marqueur est conservé si la still est encore sur le disque : relancer en skip_grab ajoute donc `marker_color` à un ancien export sans casser les liens.

### still_naming template
- Défini dans `burnin_web_settings.json` (clé `"still_naming"`).
- Tokens : `%Scene %Shot %Take %Camera_# %Clipname %Timeline %Reel_Name %Date %FPS %Resolution %Source_TC %Frame %Clip_#`
- Utilisé pour : label gallery, renommage fichier sur disque, relink skip_grab, marqueurs renommés, EDL.

### Framelines Crop (open_gate_crop)
- 3 orientations selon `burnin_web_settings.json["frameline_orientation"]` :
  - `"horizontal_16_9"` → `apply_open_gate_crop()` — extract 16:9 d'une image open gate
  - `"vertical_9_16"` → `apply_vertical_9_16_crop()` — crop portrait centré
  - `"native_ratio"` → `apply_native_ratio_crop()` — crop au ratio natif caméra
- Preset caméra dans `burnin_web_settings.json["open_gate_crop"]["preset"]` : `"arri_alexa35"|"arri_alexalf"|"sony_venice1"|"sony_venice2"|"custom"`
- Safety `< 100%` = zoom in, `> 100%` = zoom out (valeurs autorisées > 100%).

### Ordre des opérations sur chaque still (export loop)
1. OGC/Framelines crop
2. Burnins (sur l'image croppée)
3. Fit to FHD canvas (1920×1080, black bars)
4. Resize proportionnel (ignoré si fit_to_FHD actif)
5. Tag sRGB — dernière opération pixel, pour que le profil embarqué corresponde à l'image finale
6. Renommage fichier (still_naming template)

### Tag sRGB (Rec.709 → sRGB, `tag_srgb`)
- **Pourquoi** : `ExportStills()` ne tague jamais les JPEG (pas d'ICC embarqué). Sans tag, les apps color-managées de l'écosystème Apple (Preview, Photos, Safari, iPad) assument sRGB pour lire les pixels, alors que le rendu Resolve réel suit la courbe Rec.709 — léger décalage de contraste dans les tons moyens par rapport au moniteur de référence (SmallHD, Rec.709).
- **Ce que fait `apply_srgb_icc_tag()`** : convertit les pixels du profil source `ITU-R BT.709 Reference Display` vers `sRGB v4 ICC preference display class` (intent perceptuel, `ImageCms.profileToProfile`), puis embarque ce dernier dans le JPEG (`icc_profile=...` au `save()`). Le fichier reste un JPEG classique, lisible partout ; les apps color-managées récupèrent le tag et corrigent l'affichage, les autres affichent des pixels déjà proches de ce qu'elles assument (sRGB).
- **Profils** : livrés dans `Stills_Marker_python_settings/icc/` (chemin résolu via `_icc_profile_paths()`, relatif au script comme `load_burnin_web_settings`). Si l'un des deux fichiers manque, l'étape est silencieusement sautée (log `[icc] Profile(s) missing...`).
- **JPEG only** — no-op sur les autres formats (extension vérifiée en tête de fonction).
- **Compatibilité Pillow** : `ImageCms.INTENT_PERCEPTUAL` a été retiré des versions récentes de Pillow au profit de l'enum `ImageCms.Intent.PERCEPTUAL` ; le script essaie l'enum puis retombe sur l'ancienne constante (`_ICC_INTENT_PERCEPTUAL`, résolu une fois à l'import).
- **Attention à ImageOptim** : la compression post-export (`compress_mode`) peut, selon les réglages de l'app ImageOptim elle-même, stripper les métadonnées y compris l'ICC. Si le tag disparaît après compression, vérifier les préférences ImageOptim ("Strip color profile" / "ICC profile").

### Markers
- `marker_source` : "timeline" (markers sur la réglette), "clip" (markers sur les clips en MediaPool), "both".
- Les markers clip sont collectés via `collect_clip_markers()` — combine TI markers et MPI markers.
- `move_markers_to_clips` / `move_markers_to_timeline` : déplace les markers, requiert page Edit, exécuté post-boucle.
- `rename_timeline_markers` : stratégie delete-by-color + re-add pour contourner l'absence de `DeleteMarkerAtFrameNum` dans certaines versions de Resolve. Export partiel (`partial_run`) et couleur aussi présente hors plage : un marqueur à la fois via `delete_timeline_marker()` (`DeleteMarkerAtFrame`), laissé tel quel si la méthode manque ; si le ré-ajout échoue, l'original est remis.

### JSON output
- `.{timeline_name}_stills_metadata.json` — métadonnées par frame : clip, scene/shot/take, TC source, `exported_filename`, `marker_color` (couleur Resolve : Blue, Red…)
- Exporter une partie des couleurs conserve dans ce JSON les entrées des autres couleurs déjà exportées (`carry_over_entries()`) ; « Any » sans In/Out ni reel réécrit tout
- Un exemplaire de chaque JSON par dossier de stills
- `.{timeline_name}_clips.json` — liste des clips de la première piste vidéo
- Fichiers préfixés `.` (masqués sur macOS).

### Burnin web UI
- `server_save_burnin_json.py` lance un serveur HTTP local.
- Sauvegarde dans `burnin_web_settings.json`.
- La clé `"elements"` est une liste d'objets `{key, x, y, font_ratio, opacity, align, color, font_family, bold}`.
- `_CUSTOM_TO_RESOLVE` dans le script principal mappe les tokens custom → noms de champs Resolve.

## Contraintes connues de l'API Resolve

- Pas de méthode pour switcher les panneaux internes de la page Color (Gallery vs LUT vs MediaPool).
- `ExportStills()` peut retourner `None` même en succès → on détecte les nouveaux fichiers par diff de répertoire.
- `CreateGalleryStillAlbum()` peut retourner `None` sur certaines versions → fallback sur `GetCurrentStillAlbum()`.
- `DeleteMarkerAtFrameNum` absent sur certaines versions → stratégie delete-by-color + re-add.

## Installation

Le script va dans :
- **macOS** : `/Library/Application Support/Blackmagic Design/DaVinci Resolve/Workflow Integration Plugins/`
- **Windows** : `%PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Support\Workflow Integration Plugins\`

Le dossier `Stills_Marker_python_settings/` doit être copié au même niveau.
