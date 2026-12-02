# Build log (raw notes for the reports)

- 2026-12-02: Homebrew is owned by another macOS user, so `brew install ffmpeg` failed. ffmpeg 9.1 comes from conda-forge via micromamba into `~/.local/share/mamba/envs/va-ffmpeg`, linked in `~/.local/bin`.
- scdet missed a red→green cut: both colours have almost the same brightness (luma), and scdet scores the change in the picture's brightness. Test clips use red/yellow/blue. Real footage with a cut between two equally bright shots could be missed the same way.
- Owner decisions: Part 2 real-run budget $15; the owner adds ANTHROPIC_API_KEY to .env.
- Parakeet gives sub-word tokens (" qu", "ick") with times in steps of 0.08 s (2 frames at 25 fps), so word starts are never finer than 2 frames. First model load took ~100 s (download); later loads are a few seconds.
- librosa's tempo for a 120 BPM click track came out 117.5 (a coarse tempo grid). Tempo is now the mean interval over all found beats (the median also failed: beat times sit on a 23 ms grid).
