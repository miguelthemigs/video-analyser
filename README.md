# Video Analyser

Turns a short video (up to 60 s) into one `timeline.json` that Claude can read: a summary, a
transcript with times, a shot list, the audio (music, effects, silence, loudness, beats) and one
merged timeline.

Code measures (ffmpeg, Parakeet, PANNs, librosa, SigLIP 2); Claude describes each shot and writes the
summary. Everything runs on this Mac except the Claude calls, which get only chosen frames and text.

- Planning: `docs/analysis.md`, and the three source papers in `docs/source/`.
- Screens: `docs/screens/`.
- Build plan: `docs/superpowers/plans/`.
