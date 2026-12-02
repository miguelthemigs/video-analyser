# Build log (raw notes for the reports)

- 2026-12-02: Homebrew is owned by another macOS user, so `brew install ffmpeg` failed. ffmpeg 9.1 comes from conda-forge via micromamba into `~/.local/share/mamba/envs/va-ffmpeg`, linked in `~/.local/bin`.
- scdet missed a red→green cut: both colours have almost the same brightness (luma), and scdet scores the change in the picture's brightness. Test clips use red/yellow/blue. Real footage with a cut between two equally bright shots could be missed the same way.
- Owner decisions: Part 2 real-run budget $15; the owner adds ANTHROPIC_API_KEY to .env.
- Parakeet gives sub-word tokens (" qu", "ick") with times in steps of 0.08 s (2 frames at 25 fps), so word starts are never finer than 2 frames. First model load took ~100 s (download); later loads are a few seconds.
- librosa's tempo for a 120 BPM click track came out 117.5 (a coarse tempo grid). Tempo is now the mean interval over all found beats (the median also failed: beat times sit on a 23 ms grid).
- Test-set builder: shots cut from different sources carry different colour tags. When joined, ffmpeg re-initialises its filters at every join, so a filter's frame counter `n` restarts and frame-range texts landed on the wrong shot (only the first one showed). Fix: every shot is normalised to the same colour tags, and each text is burned into its own shot before joining. Every clip's frame count is checked against its truth file.
- Action takes: a very sensitive scdet (threshold 4) flags 2-4 moments per take; looked at by eye, they are camera shake and pans, not edits.
- Part 1 run: 35 clips in 1 min, all local. Every frame beat 1 fps on 26 of 26 clips with cuts.
- "Invented words" gate: every flagged word is the real first word of the voiceover, which Parakeet starts 5-7 frames (about 0.25 s) early, so it falls in the no-speech stretch just before the speech. No word was really invented. The committed rule counts it anyway (fail as scored). Fix for later: count only words that the WER alignment does not match to a real word.
- WER on the clean computer voice was 0.17 as scored: "Seven" → "7", "harbour" → "Harbor" (written forms), and one real miss ("old" → "O"). The committed scorer does not turn digits into words; a fair fix (numbers and US/UK spellings) is noted, not applied after the fact.
- PANNs at threshold 0.3 found 1 of 3 effects on the sound gate and 2 of 15 on the action clips (synthetic beeps and noise bursts score low). Thresholds are to be tuned on dev clips only (grading §2.6), so this stays a failed gate for now.
- librosa missed the first ~4.5 s of the click track on the sound gate (beats F1 0.67); on the action clips it scored 0.94.
- scdet (threshold 10) found no fade and no dissolve, and saw a white flash as 2 cuts: as expected, it is a hard-cut detector. It missed the 1-frame shot in the sweep and placed false cuts on whip pans in one skate take.
- The 29.97 fps clip: every cut found was on the exact frame (bias 0): the frame clock holds. Its F1 of 0.55 comes from whip-pan false cuts and one missed cut, not from the clock.
- The 1 fps simulation decodes every frame before selecting, so its time equals every-frame's; the time comparison in Comparison 1 says nothing about Gemini's speed.
- Part 2: B scores 0.95-1.0 on every clip. The description test is near its ceiling, so most comparisons can only tie.
- Part 2 every-frame run crashed: one select expression with ~200 eq() terms per ffmpeg call ran out of memory. Fixed: runs of frames become one between().
