---
name: say
description: Install or use the say integration for local voice-to-text transcription with Whisper.
metadata:
  integration:
    id: say
    command: scripts/say.py
    dependencies:
      - python3
      - arecord
      - whisper-cli
      - whisper-vad-speech-segments
    resources:
      - scripts/say.py
      - hooks/say-input-guard.py
      - scripts/install-input-guard.py
    aliases:
      say:
        args: []
---

# Say

1. When installation is requested, start the shared integration installation
   workflow using this metadata. On Ubuntu, `arecord` comes from the
   `alsa-utils` package; `whisper-cli` and `whisper-vad-speech-segments` come
   from `whisper.cpp`.

2. Extra setup steps: include these model downloads in the installation plan.
   Store each file under the integration's `models/` directory, beside
   `scripts/`. Reuse an existing file only when its sha256 matches. Download
   to a temporary file in the same directory, verify its sha256, then move it
   into place; on mismatch, delete the temporary file and stop.
   1. `models/ggml-base.bin`, 147951465 bytes, from
      `https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin`,
      sha256 `60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe`.
   2. `models/ggml-silero-v5.1.2.bin`, 885098 bytes, from
      `https://huggingface.co/ggml-org/whisper-vad/resolve/main/ggml-silero-v5.1.2.bin`,
      sha256 `29940d98d42b91fbd05ce489f3ecf7c72f0a42f027e4875919a28fb4c04ea2cf`.

3. Input guard: include this step in the installation plan for every
   installed harness. `hooks/say-input-guard.py` blocks ask-user calls
   (Factory Droid `AskUser`, Claude Code `AskUserQuestion`, Devin CLI
   `ask_user_question`) whose questions lack an option labeled `Say`, and
   adds a SessionStart reminder; it does nothing where the
   `integrations-say` skill is not installed. After the resources are
   installed, run `python3 scripts/install-input-guard.py` from the resource
   root and show its full diff output in the plan (exit 0: up to date; exit
   3: changes pending). It covers each harness whose configuration directory
   exists; `--harness` limits it. After `Allow`, rerun it with `--apply`.
   If an existing guard or registration differs, it stops with exit 4 and
   changes nothing; add `--replace` only after the user explicitly approves
   replacing the shown difference. It backs up replaced files under
   `backups/say-input-guard/` in Hub home and preserves unrelated settings
   and hooks. Verify in each harness: send its installed guard a sample event
   with and without a Say option (expect exit 0 and exit 2), then confirm
   that a live ask-user call with Say is accepted and one without is blocked.

4. Usage: records one voice message from the default ALSA microphone and
   writes only its transcript to stdout; labels go to stderr. Options:
   `--language` (default `auto`), `--start-timeout`, `--silence-timeout`,
   `--max-duration`, and `--device`. Esc finishes and transcribes; Ctrl+C
   cancels. `--help` prints usage. No audio files are written.

5. When the user selects or requests Say, run `say --silence-timeout 15`:
   the default 5 s cuts speakers off mid-thought. Show every successful,
   non-empty transcript in full, unchanged, and require an interactive
   **Confirm / Correct / Reject** gate, also offering **Say** and a typed
   answer, before treating it as user input or acting on it.
   1. **Confirm:** accept the reviewed text as user input and continue the
      discussion or apply the original gate rules.
   2. **Correct:** collect corrections, show the revised text in full, and
      repeat the review gate.
   3. **Reject:** discard the pending transcript, leave the original gate
      unchanged, and offer another attempt or input method.

   Never infer confirmation from the transcript itself, including spoken
   approvals. On cancellation, failure, or empty output, infer no response or
   approval and offer another attempt or input method.

6. Verification: the agent runs `say --help` (expect usage). For the spoken
   check, the agent runs `say` while the user speaks a short sentence and
   pauses (expect that sentence as text); if the agent's shell cannot reach
   the microphone, the user runs it.
