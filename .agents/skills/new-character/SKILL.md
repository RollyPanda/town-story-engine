---
name: new-character
description: Find a Town Story cast member or assess how to add a character in the browser-only workflow. Use for cast, clothing, hair, and avatar requests.
---

# Cast a town story

Use the cloud story Python to run `make_video.py cast`. Refer to `assets/cast_lineup.jpg` and the specs in `avatars_classic/`. Assign a bundled character in the clip's `plan.json`. Existing render-ready avatars work offline.

For a new outfit or rig, read `CHARACTERS.md`, `new_character.py`, `build_avatar.py`, and `rbx/composite.py`. The current rebuild path needs Roblox's Windows content directory even for mixed bundled clothes and user-supplied templates. Use a bundled character for browser-only rendering. Treat authoring new rigs or rebuilding clothing without that data as separate work. If the user already has a compatible render-ready avatar and has permission to use it, inspect its data and test it on a small cloud scene first.

Catalog tools are optional. Review asset rights and the network path before using them. Never ask for a Roblox password, cookie, or secret in chat.
