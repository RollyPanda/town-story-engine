# Town Story Engine in Codex Cloud

Use [the browser workflow](docs/browser-workflow.md) for this checkout. Work in the existing checkout for this isolated task. Create a worktree only if the user asks for one. Run Python, Blender, and FFmpeg in the cloud task. The Chrome interface is enough for the user.

## Project skills

- Setup or render diagnostics — read `.agents/skills/town-cloud-setup/SKILL.md`.
- Produce or revise a short — read `.agents/skills/make-town-video/SKILL.md`.
- Develop a premise, script, hook, or title — read `.agents/skills/town-story-scripts/SKILL.md`.
- Cast or build a character — read `.agents/skills/new-character/SKILL.md`.

The Claude instructions remain available for the upstream desktop workflow. For Codex, use these cloud commands and the project's existing staging and rendering code. Keep story changes in the clip's `script.txt` and `plan.json` wherever possible. Preserve user-supplied narration text and existing clip files.

## Narration preference

Use the [selected Fish Audio voice](https://fish.audio/m/5355e61fa47849b4bac5a3417837eb58/) for the user's future voiceovers. The voice reference ID is `5355e61fa47849b4bac5a3417837eb58`. Use it when the user asks for narration, then feed the WAV or MP3 to the engine as `audio/vo_raw.wav` or `audio/vo_raw.mp3`. Keep the setup smoke test offline. If access is unavailable, tell the user before using a different voice.

## Before delivering a video

- Read `bounce/STORY_PIPELINE.md` and the schema at the top of `bounce/tools/plan_story.py`. Show the rule in the first shot, put every line in the place it names, and use visible action and short cuts.
- Use a fresh clip name for new work. Run `make_video.py check` with the story Python and read the output. The command can exit successfully with staging findings.
- Render a small preview with one segment job. Inspect the contact sheets and sampled frames and check the MP4 with FFmpeg and FFprobe. Preserve the preview before producing a high-resolution version because the renderer uses the same output name.
- Read [production notes](my-notes/what-works.md) before sharing a preview. Check each shot at its playback speed and inspect contact frames for feet, hands, props, and scenery. Fix visible defects and rerender the affected shots before sharing.
- Use the bundled cast for first runs and either the offline voice helper or a user recording. See [the dependency and asset review](docs/cloud-review.md) before fetching optional assets, using an online voice, or publishing. Never copy credentials into the repo, an export, or chat. Produce and share files with the user through the task. External uploads need explicit authorization.
