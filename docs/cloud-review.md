# Cloud validation and third-party review

The selected checkout matched GitHub `main` at `709befbdfc002d8065014fffa1e86fe174f5b930`. Inspection covered the tracked inventory, all four Claude skills and `CLAUDE.md`, the Python dependency declarations, execution and network call sites, scene and asset layouts, and the bundled tutorial. The Cloud proxy denied access to the external Cocajola tutorial. The checkout contains its own `TUTORIAL.md` and pipeline guides.

## Pipeline and inventory

| Area | What the repository contains |
| --- | --- |
| Entry points | `make_video.py` creates a clip, prepares voice, checks staging, and launches rendering. `setup_check.py` is the upstream desktop setup tool. |
| Animation | `bounce/tools/plan_story.py` maps story beats and word times to scenes. `bounce/core`, `moves`, and `camera` handle poses, springs, action, crowds, and shots. `bounce/run.py` bakes scene data and launches Blender. |
| Picture and sound | `bounce/render` builds Eevee scenes, sets, props, and effects. `blender/rbx_import.py` loads render-ready avatars. `story_render.py`, `post.py`, and `audio_tools` assemble graded frames, captions, foley, narration, and MP4. |
| Asset production | `rbx`, `tools`, `build_avatar.py`, and `new_character.py` parse Roblox data, build outfits, and fetch optional catalog content. The rebuild path requires the Windows Roblox client content directory even when mixing bundled clothes. |
| Tracked assets | 665 asset files totaling about 153 MiB in this checkout, including 33 ready-to-render classic avatars, model arrays, animation caches, textures, generated faces, fonts, and 141 WAV files. |

Graphify indexed all 78 tracked Python files for the architecture review. The checkout contains 848 tracked files. All 150 tracked JSON files parsed, all 164 tracked PNG/JPEG assets decoded for integrity checking, all 141 WAV headers parsed, and all 32 NPZ asset bundles loaded with pickling disabled. The Python files compiled. The repo has script-based examples and shot/frame checks.

## Execution environment

| Resource | Observed on the setup machine |
| --- | --- |
| CPU | x86-64, AMD EPYC 9V74. Five logical CPUs visible, with a cgroup quota equivalent to four CPUs. |
| RAM | 32 GiB cgroup limit. No swap was visible. |
| GPU | No DRM or NVIDIA device exposed. Headless Eevee rendered with Mesa llvmpipe on the CPU. |
| Storage | 63 GiB overlay capacity and about 60 GiB free before setup. Intermediate PNGs grow with resolution and duration. |
| Execution | No shell CPU-time or file-size cap reported. The setup tool did not report a task wall-clock ceiling or a subscription quota. Treat task lifetime, snapshots, and Colab free limits as separate from the shell limits. |
| Export | FFmpeg generated H.264/AAC MP4. Headless Chromium decoded and played the exported clip through to the end. The Cloud task has SSH but showed no HTTP preview portal. Use the task's file links or Colab's browser download or Drive export. |

Blender 4.3.2 from the base image launched headless and rendered a simple scene. The Debian Cycles build needed denoising switched off for the test cube. The bundled engine's current Eevee identifier and compositor use newer Blender APIs, so the cloud launcher uses the official Blender 5.1.2 Python wheel. The first animation proof exercised the existing Eevee renderer, bundled cast, offline narration, captions, mixing, and export with zero staging or empty-frame findings. The upstream multi-beat demo staged and aligned all 38 words with the initial offline voice test, but the hall beat reported a rear-facing shot and an occluded face. The small baseline uses its own one-beat plan.

Software rendering is suitable for short proofs in this instance. The first low-resolution run took about 82 seconds for 44 frames at 180×320, including shader startup and post-processing. A sample 1080×1920 frame rendered with the final settings in about 81 seconds while other tests were running. That includes scene and shader startup. Full-resolution episodes were outside the baseline test. The final notebook fetched the pinned commit and rendered the clip in a clean Linux cloud checkout. Its export produced a byte-for-byte copy using a local Drive stand-in. Google sign-in, the live Drive mount, and the Colab download button still need a Colab session.

## Security review

- The checked-in Python tools contain network clients and subprocess calls. The baseline's engine calls use argument arrays. Setup uses PyPI wheels and the standard distribution packages, with TLS and package verification enabled. The stock desktop checker can install packages with pip, invoke system package managers, and create personal config files. Use the cloud setup script for this workflow.
- `bounce/run.py`, `make_video.py check`, and the story renderer dynamically import scene and story modules. `bounce/render/sets.py` also imports set code. Review contributed Python as executable code. Keep browser uploads to trusted story JSON, script text, and audio. The Roblox XML, LZ4, mesh and image parsers handle external binary data. The baseline reads assets already committed to the checkout.
- `rbx/fetch.py` sends the Open Cloud key to Roblox's asset delivery endpoint and fetches the returned asset URL separately. It trusts the returned location and decompresses an inbound payload. Keep catalog fetches out of default setup, and verify the source and usage terms before importing a new asset. Never use a Roblox session cookie.
- Edge TTS sends script text to Microsoft over the network. ElevenLabs sends script text with an API key and may incur charges. The upstream Kokoro path downloads model files from GitHub and does not check their hashes. The cloud voice helper uses local Flite and starts no provider request. Use a recording you have rights to for higher-quality narration.
- The initial PocketSphinx 5.0.4 wheel had a published model parser advisory. The setup pins the fixed 5.1.1 release on Python 3.13. PyPI’s version-specific advisory data returned no active entries for the final 29 Python pins. System packages have a separate advisory history. This is a source and dependency review with runtime smoke checks, with no claim of a complete audit. [PocketSphinx advisory](https://github.com/advisories/GHSA-56r5-2p2f-7cxp)

## Licensing before publishing

| Component | What to verify |
| --- | --- |
| Town Story Engine | The root MIT license applies to the project's code and docs. Keep the notice when redistributing them. |
| Roblox clothing, accessories, models, and animation data | The repo says that Roblox and individual creators retain rights. Asset IDs and cached copies do not establish permission to redistribute or monetize every asset. Check original provenance and terms for the assets in a public video. Prefer original or clearly licensed substitutes where provenance is missing. |
| Fonts | The upstream README identifies Fredoka and Montserrat as SIL OFL. The bundled font directory lacks a separate license notice. Retrieve the corresponding upstream OFL texts before redistributing the font binaries. |
| Sound | The repo records Kenney as CC0 and BigSoundBank as royalty-free with restrictions on resale of raw sounds. Check the exact source terms for sound libraries and any track you add. |
| Textures | The repo identifies the grass, concrete, and asphalt textures as ambientCG CC0. |
| Tools and models | Blender is GPL; FFmpeg's terms depend on its build and linked codecs. Flite and voices have bundled notices. Preserve applicable obligations if redistributing the software or its model files. |

[Repository license](../LICENSE) · [Sound sources](../assets/sfx/LICENSES.md) · [Texture sources](../assets/textures/LICENSES.md)
