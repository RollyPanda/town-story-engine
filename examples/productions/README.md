# Town Story Engine productions

The [browser workflow](../../docs/browser-workflow.md) covers setting up Codex Cloud, testing Blender, and exporting MP4. The [Colab notebook](../../notebooks/Town_Story_Engine_Colab.ipynb) is an alternate browser-only route for the baseline engine.

| Project | Files |
| --- | --- |
| **Tomorrow Came to Collect** | [Production sources](tomorrow_collect_full/) include the final script, shot plan, custom scene staging, aligned timing reference, and segmented render and assembly scripts. |
| **Don’t Let Go** | [Production sources](dont_let_go/) include the script, shot plan, layout, lighting and scenery code, caption timing reference, render scripts, and [orchard tree provenance](dont_let_go/tree_assets/PROVENANCE.md). See the [Apple script](../../scripts/dont_let_go_apple.md) and [earlier drafts](../../scripts/). |
| **The Last Upgrade** | [Cinematic production outline](../../scripts/the_last_upgrade_outline.md) and [narration and dialogue script](../../scripts/the_last_upgrade_script.md). The outline includes the 2:57 Shorts edit. |
| **Bloxorii** | [Render-ready R6 avatar](../../assets/avatars_classic/bloxorii/), [outfit spec](../../avatars_classic/bloxorii.json), and [builder](../../tools/build_bloxorii.py). Use `bloxorii` as the actor’s `avatar` in a story plan. |

## Restore an archived production

Copy its folder into `bounce/clips/` under the same name in a fresh workspace. The custom scripts locate the engine and shared assets from that location. Existing workspaces may already have a clip with that name. Keep the existing version or make a separate copy before restoring it.

- **Tomorrow Came to Collect.** Provide the narration take corresponding to `timings.json` as `audio/vo.wav` inside the restored clip, then run `bash bounce/clips/tomorrow_collect_full/run_segmented.sh`. The film is assembled at `bounce/clips/tomorrow_collect_full/review.mp4`.
- **Don’t Let Go.** Provide the narration take corresponding to `audio/segments.json` as `audio/vo_raw.wav` inside the restored clip. Run `TOWN_PREVIEW_DIR=expression_revision /workspace/.town-story-runtime/venv/bin/python bounce/clips/dont_let_go/episode.py prepare`, then `bash bounce/clips/dont_let_go/render_full_resolution.sh`. The full render writes to the clip’s `final_1080/` directory and copies the film to the task’s shared downloads folder.

The packaged timings are tied to the original takes. If you record a new take, align it before rendering. The cloud task’s downloads contain the original finished MP4s and narration and render intermediates remain in its clip directories.
