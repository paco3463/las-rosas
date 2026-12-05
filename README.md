# Las Rosas: homepage concept

A homepage concept for **Las Rosas**, the Allapattah dive bar and live-music room at 2898 NW 7th Ave, Miami.

The home page opens on a 3D rose built in Blender. As you scroll, the petals fly in from outside the frame and assemble into a rose that slowly spins. Behind it, the Las Rosas neon rose (traced from their logo) flickers on against a brick wall framed in red neon. Then the rose drops straight down out of frame, focus racks to the sign, and the homepage lands on top of it.

Pages: **Home** (`index.html`), **Events** (`events.html`) and **Hours** (`hours.html`).

## How the scroll rose works

- `blender/build_scene.py` builds the whole scene in Blender 5.2 from nothing: the rose (27 petals, sepals, stem with thorns), the brick wall, the neon sign on a wire panel, red neon tubes, stage beams and haze, plus the animation (200 frames). It renders two cameras: **desktop** (2560×1440) and **mobile** (1440×2560, framed for phones).
- `tools/process_frames.py` adds the neon bloom and a crimson grade, then writes WebP frames in four sizes: `d2560`, `d1920`, `m1440`, `m1080`.
- `assets/js/intro.js` scrubs the frames on a canvas as you scroll. It picks the frame set for the screen (portrait phones get the mobile camera, high-DPI screens get the larger frames), loads coarse-to-fine so scrubbing works right away, and shows a still for people who turn off motion.

Rebuild everything:

```bash
cd blender
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P build_scene.py -- --save las_rosas.blend
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P build_scene.py -- --render desktop --out renders/desktop
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P build_scene.py -- --render mobile --out renders/mobile
cd .. && python3 tools/process_frames.py --force
```

The neon sign comes from `tools/trace_logo.py`, which traces the rose line art from the current site into even-width neon lines (`blender/rose_outline.json`, `assets/img/rose-neon.svg`). Swap in the original vector logo when the bar sends it.

## Editing content

Everything the pages show (hours, events, address, booking email) lives in `assets/js/data.js`.

- **Hours** are from an older Time Out listing (Wed–Sat, 6 PM–3 AM). **Confirm with the bar.** The "Open now" status runs on Miami time.
- **Upcoming events are samples** (`sample: true`) that show the format. They sit on the calendar relative to today so the page never looks empty. Replace them with real nights (give each a `date: "YYYY-MM-DD"`).
- **The archive** (`sample: false`) holds real past nights from Miami New Times and Miami & Beaches listings: the August 2025 reopening, the 1 Year Anniversary, Black Celebration, Halloween: Night of Covers and Roseblood Deathmatch III.

## Photos and video

The live photos and the video loops in `assets/media/` come from show footage shot at Las Rosas. The home page's stage video plays a landscape camcorder clip on wide screens (`stage-wide.mp4`) and a vertical 4K clip on phones (`stage-tall.mp4`).

## Run it locally

```bash
python3 -m http.server 8822
```

Then open http://localhost:8822. It's a static site (no build step), so it can go straight onto GitHub Pages or any host.
