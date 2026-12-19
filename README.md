# Resolve Stills Markers Exporter

![Resolve plugin Window](Stills_Marker_python_settings/burnin_ui/examples/Resolve_plugin_Window.png)        

## Overview

Resolve Stills Markers Exporter is a DaVinci Resolve Workflow Integration plugin that allows you to:

- Grab stills from timeline markers, clip markers, or both
- Export stills to disk
- Rename stills and gallery labels using clip metadata (Scene/Shot-Take Cam format)
- Automatically create or reuse a gallery album named after the current timeline
- Move timeline markers onto their corresponding clip (Media Pool item markers)
- Restrict all operations to the timeline In/Out range
- Export all marker colors or only the ones you pick, each into the sub folder of your choice
- Limit all operations to one reel of the timeline (the current one, or any from the menu)
- Apply customizable burn-ins via JSON layout
- Apply cinematic blanking (aspect ratio mask: bars, frame, or both) — with None and Custom ratio options
- Export marker-based EDL files
- Remove DRX files automatically
- Optionally compress exported images with ImageOptim
- Framelines Crop: extract delivery or native-ratio area from open-gate stills, with three orientations (H 16:9, V 9:16, Native Ratio) and safety area %
- Open destination folder in Finder after export
- Export burn-in presets as Resolve-compatible XML
- Import and browse existing Resolve burn-in presets
- Push presets directly into Resolve

---

## Requirements

- DaVinci Resolve 18 or higher
- Python 3.6 or higher
- Pillow (Python Imaging Library)

The script attempts to install Pillow automatically if not found.

---

## Pillow Installation

### macOS

1. In Resolve: Workspace → Console → Py3 tab
2. Run:

```python
import sys
print(sys.version)
```

3. In Terminal:

```bash
python3 -m ensurepip --upgrade
python3 -m pip install --upgrade pip
python3 -m pip install --upgrade Pillow
```

Replace `python3` with your actual version if required.

---

### Windows

```bash
py -m ensurepip --upgrade
py -m pip install --upgrade pip
py -m pip install --upgrade Pillow
```

---

## Installation in DaVinci Resolve

Copy the script into the Workflow Integration Plugins folder and restart Resolve.

macOS:
```
/Library/Application Support/Blackmagic Design/DaVinci Resolve/Workflow Integration Plugins/
```

Windows:
```
%PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Support\Workflow Integration Plugins\
```

Launch from:

Workspace → Workflow Integration

---

## Choosing What to Export

### Reel

The **Reel** menu limits the run to one reel of the timeline: the one under the playhead when the window opens (**Current**), or any other from the list. It can be combined with **Restrict to In/Out**. The choice is not saved: the window always opens on **All reels**.

Reel names come from the clip's **Reel Number** metadata, otherwise from the roll in the clip name (`A207C001…` → `A207`), otherwise from **Reel Name**.

### Marker colors and sub folders

- **Any** exports every color into the main export folder.
- Pick a color, then click **+** to add another one (**−** removes it). Only the listed colors are exported, and each line shows its number of stills.
- **Sub folder** is free text. Leave it empty to use the main export folder, give two colors the same name to group them, or type `/` to nest folders (`QC/Focus`).
- Colors and sub folder names are remembered for the next run.

Example:

| Color | Sub folder |
|---|---|
| Blue | *(empty)* |
| Green | `Posters` |
| Pink | `QC` |

```
MyTimeline/
└── Stills_MyTimeline/
    ├── MyTimeline_stillsMarkers.edl
    ├── (Blue stills)
    ├── Posters/
    └── QC/
```

Each folder gets its own hidden metadata JSON files, so it can be opened on its own in Stills Manager. There is a single EDL, in the main export folder.

### Export folder name

**Create sub folder** can be followed by the timeline name with **Append timeline name**. **sep.** is the text placed between the two (`_` by default), spaces included. A `/` puts the timeline folder inside the sub folder.

Exporting a single reel, an In/Out range or some of the colors into an existing export keeps the metadata of the stills already there.

---

## Burn-In Web Editor

![Burn In Web Editor capture](Stills_Marker_python_settings/burnin_ui/examples/Burnin_Preset_UI_in_web_server.png)

The plugin includes a web-based burn-in layout editor with:

- Drag & drop burn-in elements
- Magnetic snapping during drag (Shift to disable) — snaps to grid axes and other tokens
- Font size (pt), family, weight, color, opacity
- Background opacity per element
- Custom template builder using metadata tokens
- Token search and favorites panel
- Cinematic blanking preview — ratio selector with **None** (no bars) and **Custom** (free numeric ratio) options
- Safe guides preview
- Framelines Crop settings: orientation (**H 16:9** / **V 9:16** / **Native Ratio**), native format preset, custom resolution, safety area % (>100% supported), X/Y offset
- Frameline overlay: canvas dims outside the active frameline; frameline can exceed canvas bounds at >100% safety
- Drag-and-drop image onto the canvas for a live preview with your own stills
- Direct JSON save
- Undo (Cmd/Ctrl+Z) and Redo (Cmd/Ctrl+Y)
- Save shortcut (Cmd/Ctrl+S)
- Delete selected token (Delete / Backspace)
- Move selected token with arrow keys (0.1% step) — hold Shift for 1% step
- Double-click on Frameline / X / Y labels to reset to default values

Configuration file:

```
Stills_Marker_python_settings/burnin_web_settings.json
```

---

## JSON Server

Start the local JSON server from the plugin folder:

```bash
cd /Library/Application\ Support/Blackmagic\ Design/DaVinci\ Resolve/Workflow\ Integration\ Plugins/Stills_Marker_python_settings
python3 server_save_burnin_json.py
```

---

## DaVinci Resolve Interoperability

### Import presets from Resolve

The editor reads `SlatePresetList.xml` from the Resolve project library and displays all existing burn-in presets. You can browse and load them as a reference.

### Export to XML

Generates a Resolve-compatible `FontRenderItemVec` XML file ready to import in Resolve (Burn In → Import).

The exported file is named `<preset name> Burn In.xml` following Resolve's own naming convention.

Elements mapped to Resolve auto-fill types (Record TC, Source TC, Scene, Take, Shot, Camera, Good Take, Reel Name, etc.) are exported as native Resolve types. Custom text elements are mapped to Resolve's Custom Text1/2/3 slots (maximum 3 per preset).

### Send to Resolve

Send the preset directly to Resolve without leaving the editor. Resolve picks up the preset on restart.

---

## Magnetic Snapping

When dragging elements on the canvas, they automatically snap to:

- Safe zone axes (standard horizontal and vertical guides)
- Other elements' positions

A blue guide line is drawn on the axis being snapped to.
Hold **Shift** while dragging to disable snapping temporarily.

---

## Metadata Tokens

The editor exposes the full DaVinci Resolve metadata dictionary. Tokens are grouped into categories and can be searched by name. A favorites row gives quick access to the most common tokens.

### Favorites (always visible)

```
%Timeline         %Clipname         %Camera_#
%Scene            %Shot             %Take
%Start_TC         %End_TC           %Shoot_Day
%ISO              %White_Balance    %Date
%Reel_Name        %Resolution       %FPS
%Source_TC        %Good_Take        %Video_Codec
%Source_Resolution %File_Name       %Duration
```

### File / Clip

```
%File_Name        %Clip_Directory   %Video_Codec
%Start_TC         %End_TC           %Duration
%Start_Frame      %End_Frame        %Frames
%FPS              %Resolution       %Data_Level
%Audio_Channels   %Date_Modified    %KeyKode
%Clipname         %Reel_Name        %File_Path
%Usage            %Clip_Type        %Clip_#
%In               %Out              %Version
%Group            %Drop_Frame       %Has_Keyframes
%EDL_Clip_Name    %Subclip
```

### Scene / Shot / Production

```
%Scene            %Shot             %Take
%Angle            %Good_Take        %Shoot_Day
%Date_Recorded    %Roll_Card        %Comments
%Program_Name     %Episode_#        %Episode_Name
%Shot_During_Ep   %Location         %Unit_Name
%Setup            %Day_Night        %Environment
%Shot_Type        %Format           %Safe_Area
%Timelapse_Interval %People         %Category
%Subcategory      %Keywords         %Move
```

### Camera

```
%Camera_#         %Camera_Type      %Camera_Serial
%Camera_ID        %Camera_Notes     %Camera_Format
%FPS              %TC_Type          %Camera_Firmware
%Camera_Manufacturer %Camera_Position
%Camera_Pan_Angle %Camera_Tilt_Angle %Camera_Roll_Angle
%Shutter_Angle    %Shutter_Type     %ISO
%White_Balance    %White_Balance_Tint %Sensor
%Sensor_Area      %Media_Type       %Monitor_Color_Space
%Monitor_LUT      %LUT_Used         %LUT_Used_On_Set
%RAW              %H_Flip           %V_Flip
```

### Lens

```
%Lens_Type        %Lens_#           %Lens_Notes
%Aperture         %Aperture_Type    %Focal_Length
%Distance         %Filter           %ND_Filter
%PAR_Notes        %Asp_Ratio_Notes  %Gamma_Notes
%Color_Space_Notes
```

### Post / Color

```
%LUT1             %LUT2             %LUT3
%Lab_Roll         %Colorist_Notes   %CDL_SOP
%CDL_SAT          %IDT              %Input_LUT
%Input_Color_Space %Input_Sizing_Preset %Input_Sizing
%Edit_Sizing      %Slate_TC         %Graded
%HDR_Graded       %Noise_Reduction  %Proxy_Clip
%Fusion_Composition %Magic_Mask     %Codec_Bitrate
%Render_Resolution %Compression_Ratio
```

### 3D / Stereo

```
%S3D_Shot         %S3D_Eye          %S3D_Notes
%S3D_Sync         %IA               %FG
%CV               %BG               %Convergence_Adj
%3D_Rig_Type      %3D_Rig_ID        %Rig_Inverted
%Eye
```

### VFX

```
%VFX_Shot         %VFX_Markers      %VFX_Notes
%Framing_Chart    %Color_Chart      %Grey_Chart
%Lens_Chart       %VFX_Grey_Ball    %VFX_Mirror_Ball
```

### Audio

```
%Audio_Recorder   %Deck_Serial      %Deck_Firmware
%Audio_Notes      %Embedded_Audio   %Audio_File_Type
%Audio_Media      %Sound_Roll       %Audio_TC_Type
%Audio_Start_TC   %Audio_End_TC     %Audio_Dur_TC
%Sample_Rate      %Audio_Sample_Rate %Audio_FPS
%Audio_Bit_Depth  %Audio_Offset     %Bit_Rate
%Tone             %FSD
%Track_1 … %Track_24
```

### Custom template syntax

Any combination of tokens and free text is supported:

```
%Scene / %Shot - %Take %Camera_#
```

If `Good_Take = "1"`, the token renders as `*`.

---

## Cinematic Blanking

The **Ratio** selector controls the delivery format bars drawn over the image.

| Value | Behaviour |
|---|---|
| **None** | No ratio applied — full frame, no bars or frame lines |
| 1.33 … 2.40 | Standard delivery ratios |
| **Custom** | Type any numeric ratio (e.g. `1.5`) — the field narrows the dropdown to 2/3 and shows the input in the remaining 1/3 |

Mask styles:

- **Bars** — solid black letterbox/pillarbox
- **Frame** — white border line only
- **Bars + Frame** — both combined

Mask opacity is respected during export.

---

## Export Pipeline

1. Grab still
2. Export to disk
3. **Framelines Crop** (if enabled) — orientation determines function:
   - H 16:9 → upscale to 1920×1080
   - V 9:16 → centre crop, no upscale
   - Native Ratio → crop to sensor ratio, resize to `round(1080 × ratio) × 1080`
4. **Apply blanking mask + burn-ins** on the cropped frame
5. **Fit to FHD canvas** (if enabled) — embeds result in 1920×1080 black canvas
6. Resize by percentage (if enabled; skipped when Fit HD active)
7. Save final image
8. Optional ImageOptim compression (macOS)

---

## Core Features

- Metadata-driven renaming of stills, gallery labels, timeline markers, and clip markers
- Gallery album auto-created (or reused) from the current timeline name
- Move timeline markers to Media Pool clip markers
- In/Out range and reel protection: markers outside the selection are kept as they are
- Pick the marker colors to export, each with its own sub folder
- Duplicate check: a still identical to the previous one is grabbed again, then reported if it stays identical
- JSON-based burn-in layout
- Custom template engine with mixed tokens and text
- Automatic star for Good_Take
- Full Resolve metadata token support (130+ tokens)
- Token search and favorites
- Cinematic blanking
- Per-element font, color, opacity, and background opacity
- Magnetic snapping with visual guides (Shift to disable)
- Undo (Cmd/Ctrl+Z) and Redo (Cmd/Ctrl+Y)
- Save shortcut (Cmd/Ctrl+S)
- Delete selected token (Delete / Backspace)
- Move selected token with arrow keys (0.1% step) — hold Shift for 1% step
- Export burn-in preset as Resolve XML
- Import/browse existing Resolve presets
- Push preset directly into Resolve's SlatePresetList.xml
- Remove .drx files
- Resize exported stills
- Restrict grab between In/Out
- Marker-based EDL export
- Optional ImageOptim compression (JPEG + PNG)
- Framelines Crop: H 16:9 (upscale to 1920×1080), V 9:16 (side crop, no upscale), or **Native Ratio** (crop to sensor aspect, resize to native-ratio HD), with safety area % (>100% supported) and native format presets (Arri, Sony Venice)
- Open destination folder in Finder after export

---

## Framelines Crop

Designed for cameras that shoot in an open-gate (native sensor) format. The orientation is set in the Burn-In Web Editor and determines how the still is processed. Enable with the **Framelines Crop** checkbox in the plugin.

**Supported presets:**

| Preset | Native resolution |
|---|---|
| Arri Alexa35 4.6K OG | 4608 × 3164 |
| Arri AlexaLF 4.5K OG | 4448 × 3096 |
| Sony Venice 1 6K 3:2 | 6048 × 4032 |
| Sony Venice 2 8.6K 3:2 | 8640 × 5760 |
| Custom | user-defined W × H |

### Horizontal 16:9

Extracts the 16:9 delivery area from a wider sensor still and upscales it to 1920×1080 before applying burn-ins.

Two cases are handled automatically:
- **Timeline export (pillarboxed)**: content is centred in a 16:9 frame — the plugin detects the content width, crops the 16:9 centre, and upscales
- **Full sensor export**: the native ratio is wider than 16:9 — the plugin crops the 16:9 centre vertically and upscales

### Vertical 9:16

Crops the centre 9:16 area from a 16:9 still. No upscale — the output image has the dimensions of the crop. Burn-ins fill the full cropped frame (no cinematic blanking applied). The Native Format preset is not used in this mode.

### Native Ratio

Crops the still to the camera's native sensor aspect ratio and resizes to a native-ratio HD frame.

Output dimensions: `OUT_H = 1080`, `OUT_W = round(1080 × native_w / native_h)`.

Example — Sony Venice 1 6K 3:2 → output 1620 × 1080.

Cinematic blanking (delivery ratio bars) and burn-ins are then applied on top of this native-ratio frame. Enable **Fit to FHD** after to embed the result in a 1920 × 1080 black canvas if needed.

### Safety Area

Symmetric inset applied to the crop area.
- `< 100%` zooms in (crops tighter)
- `= 100%` crops exactly to the defined ratio
- `> 100%` zooms out (crops wider, up to the image bounds)

### X/Y Offset

Shifts the crop window relative to the image centre (% of image dimensions), allowing off-centre framing. Double-click the **X** or **Y** label in the web editor to reset to 0.

---

## Known Limitations

- Resolve does not allow GUI locking during script execution. Opening modal windows or automatic backups during execution may cause failures.
- Resolve supports a maximum of 3 Custom Text slots per burn-in preset. Elements that do not map to a Resolve native type count toward this limit.
- Send to Resolve: Resolve must be restarted or the project re-opened to pick up the change.
- When a run is limited to an In/Out range or a reel, markers of a color that also exists outside are renamed or removed one at a time. If Resolve cannot delete a single marker, they are left as they are.
- The window cannot grow while it is open: **+** and **−** close it and open it again with the same settings.
- Gallery still labels may not contain `/` (filesystem restriction). The plugin automatically replaces `/` with `-` in exported labels while keeping `/` in timeline and clip marker names.

---

Designed for professional post-production workflows requiring structured, metadata-driven still exports with customizable burn-ins.