# Las Rosas: homepage concept

A homepage concept for **Las Rosas**, the Allapattah dive bar and live-music room at 2898 NW 7th Ave, Miami.

The home page opens on a 3D rose built in Blender. As you scroll, the petals fly in from outside the frame and assemble into a rose that slowly spins. Behind it, the Las Rosas neon rose (traced from their logo) flickers on against a brick wall framed in red neon. Then the rose drops straight down out of frame, focus racks to the sign, and the homepage lands on top of it.

Pages: **Home** (`index.html`), **Events** (`events.html`), **Play here** (`play.html`, the band and DJ submission form) and **Hours** (`hours.html`). The footer links to **Terms of Use** (`terms.html`), **Privacy** (`privacy.html`) and **Accessibility** (`accessibility.html`, the ADA statement).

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

## Play here: band submissions

`play.html` is where bands, solo artists, DJs and promoters ask to play. The form asks for the act, genre, home city, a music link, a live video, the dates they want, their usual crowd, a bill they'd share and their contact details. Required fields are checked before it sends, and a hidden field catches spam bots.

Where submissions go is set in `assets/js/data.js` under `submissions`:

- **`endpoint` empty (how it ships):** the form opens the visitor's email app with a message to `email` (the booking address) already written, subject "Band submission: <act> (<genre>)". In case no email app opens, the page shows the same text with a copy button.
- **`endpoint` set:** the form posts straight to a form service and shows "Sent." No email app needed. Any service that takes a normal form post works, for example Formspree (`https://formspree.io/f/<id>`), Basin, or a Google Apps Script web app that adds each submission to a Google Sheet. If the service fails, the form falls back to the email.

## Terms, privacy and accessibility

The three legal pages are plain-English drafts written for this site, dated December 6, 2026. Before launch:

- Have the bar's lawyer read them, and add the business's legal name if they want it on the pages.
- Swap nayra@lasrosasmiami.com for a general inbox if the bar has one (it's the contact on all three).
- Keep the privacy page true: it says the site has no analytics, ad cookies or tracking pixels. If any get added, update the page the same day.
- The accessibility page aims at WCAG 2.1 AA. A statement doesn't protect a site on its own: the site has to work. Re-check contrast, alt text, keyboard use and form labels whenever pages change.

## Search and AI crawlers

- `robots.txt` lets every search engine in and names the AI search and assistant crawlers (ChatGPT, Claude, Perplexity, Google, Apple, Bing, DuckDuckGo, Meta) so it's clear they're welcome. Only the build folders (`blender/`, `tools/`) are kept out.
- `llms.txt` is a short plain-text summary of the bar for AI assistants: what it is, where, hours, the music, how to book, and the pages.
- `sitemap.xml` lists the four pages. Every page has a canonical link, and the home and play pages carry structured data (schema.org).
- All of these use `https://lasrosasmiami.com/`. Change the domain in these files if the site launches somewhere else.
- While the concept runs on GitHub Pages (https://paco3463.github.io/las-rosas/), each page's share image (`og:image`) points at the Pages copy so texted links show a picture. Point it back at `https://lasrosasmiami.com/assets/img/share.jpg` at launch. `.nojekyll` tells Pages to serve the files as they are.

## Photos and video

The live photos and the video loops in `assets/media/` come from show footage shot at Las Rosas. The home page's room section plays a 3:4 phone clip from a show (`room-clip.mp4`, 10 s cut from the band's footage): full screen on phones, and on wide screens sharp in a panel on the right with a blurred copy behind (`room-blur.mp4`), because the source is only 640 px wide. The "Loud in here" strip opens with a live clip (`live-room.mp4`), then the photos. The Play here header still uses `stage-wide.mp4` / `stage-tall.mp4`.

## Run it locally

```bash
python3 -m http.server 8822
```

Then open http://localhost:8822. It's a static site (no build step), so it can go straight onto GitHub Pages or any host.
