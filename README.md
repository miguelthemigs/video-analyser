# Video Analyser

Turns a short video (up to 60 s) into one `timeline.json` that Claude can read: a summary, a
transcript with times, a shot list, the audio (music, effects, silence, loudness, beats) and one
merged timeline.

Code measures (ffmpeg, Parakeet, PANNs, librosa, SigLIP 2); Claude describes each shot and writes the
summary. The measuring tools run locally; Claude gets the chosen frames and text.

- Planning: `docs/analysis.md`, and the three source papers in `docs/source/`.
- Screens: the mockups are in `docs/screens/`; the real ones are in `web/` (React + Vite).
- Build plan: `docs/superpowers/plans/`.

## Run the screens

```
cd web && npm install && npm run build && cd ..
uv run va serve          # http://127.0.0.1:8765
```

Drop a video, watch the steps run, read the result, and tick two runs of the same video to compare
them. Each run is saved in `runs/<run id>/`. `ANTHROPIC_API_KEY` must be in `.env`; every analysis
calls Claude (about $0.03 to $0.10 for a 20-second clip).
