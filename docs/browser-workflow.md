# Make a Town Story Engine video in Chrome

Use Codex in ChatGPT to write and stage the short. Blender and FFmpeg run in the Cloud task. You can save the finished MP4 through the task, or use the Colab notebook to export it to Google Drive. The baseline uses bundled assets and an offline English voice. It needs no Claude account, local install, Roblox login, or API key. Codex usage counts toward the limits of your ChatGPT plan.

## First run in Codex Cloud

1. In Chrome, open [Codex](https://chatgpt.com/codex) and connect the GitHub repository. Review and save the Town Story Engine environment draft, then publish the environment to use it in new tasks. Open a task with that environment and the checkout containing `AGENTS.md` and `scripts/cloud/`.
2. Send Codex this request. **“Set up Town Story Engine in this cloud task, run the smoke test, and give me the rendered MP4.”** Codex runs the steps below. A successful run prints a verified MP4 path and leaves a contact sheet beside it.
3. Open the MP4 provided by Codex in the task or use the file's **Save as** action if your client offers it. Play it in Chrome and listen to the narration. For a Drive copy or when the task's file download is unavailable, use the notebook below.

The commands Codex runs in the Cloud checkout are:

```bash
cd /workspace/town-story-engine
bash scripts/cloud/setup.sh
bash scripts/cloud/smoke.sh
```

Setup uses the Cloud image's `uv`, Mesa, and FFmpeg with Flite and libx264. It creates an isolated Python 3.13 environment next to the repo with exact versions from `scripts/cloud/requirements.lock.txt`. The Blender Foundation's `bpy` package supplies the Blender 5.1.2 renderer. The launcher runs the trusted Python scene code in headless Eevee with Mesa software graphics. Use an absolute `TOWN_RUNTIME_DIR` to choose a different writable install directory. Run setup again to restore or update the pinned environment.

## Produce a short

Ask Codex to make an original short from a premise or supply your own script. A one-line test or a 5–10 second proof makes a good first project. Ask for a small preview before committing compute time to full resolution.

1. Codex creates `bounce/clips/<slug>/` and stages `plan.json` using `bounce/STORY_PIPELINE.md`, the supplied cast, and sets. The plan's beat text follows the narration in order.
2. It synthesizes the script offline with Flite or uses your uploaded `vo_raw.wav` or `vo_raw.mp3`. The engine aligns caption timings with PocketSphinx. The timing target can speed up a take within the engine's limits. It does not pad short takes to the target length.
3. It checks the staging, renders a preview, and inspects the contact sheets. It fixes framing and timing problems in the plan and repeats those checks.
4. It renders the requested resolution, verifies that the MP4 decodes and contains video and audio, and gives you the file. Save the script, plan, and any recording you want to keep. The repo ignores generated clip directories, and a different task may start without them.

For reference, here are the cloud commands for a clip named `my_short`. Codex runs these for you.

```bash
python_cloud=/workspace/.town-story-runtime/venv/bin/python
"$python_cloud" make_video.py new my_short --script /path/to/script.txt
# Fill in bounce/clips/my_short/plan.json before the next step.
bash scripts/cloud/voice.sh my_short 15
"$python_cloud" make_video.py check my_short
bash scripts/cloud/render.sh my_short --res 270x480 --samples 4 --quality preview
"$python_cloud" bounce/tools/frame_qc.py bounce/clips/my_short
ffmpeg -nostdin -v error -xerror -i bounce/clips/my_short/out.mp4 -f null -
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate:format=duration bounce/clips/my_short/out.mp4
```

Read the staging check's printed findings even if it exits successfully. Look at `sheet_*.jpg` before delivery. To replace a generated voice after a script edit, move the old generated `vo_raw.wav` out of the audio folder before rerunning the helper. Keep a separate copy of the preview before final rendering. For a final render use `bash scripts/cloud/render.sh my_short --res 1080x1920 --samples 24 --quality final`. For a post-only edit to a complete render, use `bash scripts/cloud/render.sh my_short --only-post`.

The render helper invokes the engine with one render job by default. It combines the complete encoded picture and mixed audio for the browser MP4. The engine's stock export can trim reordered H.264 frames when the audio ends slightly earlier. The cloud helper also moves the MP4 index to the beginning of the file for fast playback startup.

## Bring in new assets

Share asset links or upload the files through Chrome. For a Roblox outfit, include the Marketplace URLs and whether the character should use R6 or R15. The existing engine uses R6. For a Studio model, supply a Creator Store link or an `.rbxm` or `.rbxmx` export when available. For Blender scenery, send the listing link, a `.blend` with packed textures, or a `.glb`. For animation, supply the animation ID or a keyframe export and name the source rig. Match unfamiliar animation rigs to the cast and test the joints and contact before using the motion in a full scene.

Keep each source link and its license with the asset. For an off-platform render, use original assets or ones with appropriate external-use permission. Use the [Roblox Creator Store Terms](https://en.help.roblox.com/hc/articles/21308223046932-Creator-Store-Terms) and [BlenderKit licenses](https://www.blenderkit.com/docs/licenses/) to check the terms. The [production archive](../examples/productions/) includes an example of retaining provenance for the orchard trees.

## Google Colab fallback

1. In Chrome, save [the notebook](../notebooks/Town_Story_Engine_Colab.ipynb) and open [Google Colab](https://colab.research.google.com/). Choose **File → Upload notebook**, then select it.
2. Choose a free **CPU** runtime and run the setup cells. The notebook fetches the tested GitHub commit, installs the cloud dependencies, and adds its embedded copies of the cloud scripts. Keep the commit pinned unless you review and test the new revision.
3. Leave `MODE = "smoke"` for the test animation. For your own short, ask Codex for `script.txt` and `plan.json`, save them through Chrome, switch to `MODE = "custom"`, and upload both when prompted. You may also upload one WAV or MP3 with the notebook's expected filename.
4. Run the export cell and authorize the Google Drive mount in Colab. The MP4 goes to **My Drive → Town Story Engine**. Set `EXPORT_TO_DRIVE = False` for the Colab browser download. Save the file before disconnecting.

Colab is a second place to run the same CPU workflow. Free runtime duration and hardware vary, and GPU allocation alone does not establish the OpenGL support that Eevee needs. Use a short proof and export early. The notebook assumes it can read the GitHub commit. For a private fork with unpublished changes, use the Codex checkout unless you have a separate approved GitHub access setup for Colab.

See the [validation and asset review](cloud-review.md) for measured capabilities and licensing details.
