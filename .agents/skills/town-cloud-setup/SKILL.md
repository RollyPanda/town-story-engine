---
name: town-cloud-setup
description: Install, verify, or troubleshoot the Town Story Engine on Codex Cloud. Use for project onboarding, missing tools, Blender startup, and first renders.
---

# Set up Town Story Engine in the cloud

Read `docs/browser-workflow.md`. Use the task's checkout and run the commands in Cloud. The user's Chrome session only needs ChatGPT and a way to view or save the finished file.

1. From the repository root run `bash scripts/cloud/setup.sh`. It installs the pinned offline workflow in a directory next to the checkout and checks Blender, Python imports, and FFmpeg's Flite filter.
2. Run `bash scripts/cloud/smoke.sh`. It creates a fresh clip, makes and aligns the narration, checks staging, renders with Eevee, and decodes the final H.264/AAC MP4. Read the actual output and inspect the contact sheet.
3. Use the story Python and the Blender launcher from the runtime directory in future commands. See the browser guide for exact paths and for switching from a small preview to a final render.
4. If setup fails, inspect the missing prerequisite or render error before retrying. Debian's bundled Blender 4.3.2 can render a cube but lacks this repo's current renderer APIs. The script uses Blender 5.1.2 with software graphics. A successful Blender version check alone cannot establish that rendering works.

The existing desktop setup checker can create local settings and try system installers. Use the cloud script for this workflow. Optional asset fetching, neural voices, and dubbing are outside the initial smoke test.
