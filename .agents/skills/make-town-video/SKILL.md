---
name: make-town-video
description: Stage, narrate, check, preview, revise, or render an original Town Story Engine animation from a script or premise in Codex Cloud.
---

# Make a town story video

1. Use the user's script as supplied. For a premise, use the `town-story-scripts` skill. If the user gave a clear production request, proceed through to the requested output. If they asked for ideas only, give them scripts or pitches to choose from.
2. Read `bounce/STORY_PIPELINE.md`, the `bounce/tools/plan_story.py` schema, and `examples/demo/plan.json`. Use the project's setup skill if the cloud runtime is missing.
3. Use `make_video.py new <slug> --script <file>` with the cloud story Python. Fill in the cast and every beat in `plan.json`: correct set, marks, and timed verbs. Use the bundled cast. Stage the first action at the start. Use shot overrides for coverage, keeping cuts below three seconds.
4. Run `bash scripts/cloud/voice.sh <slug> <seconds>` for offline English narration and alignment. It also accepts one existing recording named `audio/vo_raw.wav` or `audio/vo_raw.mp3`. If the script changed, refresh generated narration explicitly while preserving user recordings.
5. Run `make_video.py check <slug>` and read its findings. Fix visible staging issues. Run `bash scripts/cloud/render.sh` with the preview settings from the browser guide. Run `bounce/tools/frame_qc.py`, then look at the contact sheets for empty frames, cramped views, and beats that fail to show the line.
6. Render the requested deliverable with the same staged plan. Use FFprobe and FFmpeg to verify the encoded MP4 and confirm which resolution and streams passed. Link the file. Ask for a listening check if audio was only verified programmatically.

For caption, music, or mix-only revisions, see `bounce/STORY_PIPELINE.md` and `--only-post`. For picture revisions, change the plan and rerun staging and rendering. Preserve the previous export before either operation.
