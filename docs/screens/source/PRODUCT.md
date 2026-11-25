# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

React + Vite frontend, kept separate from a Python backend (FastAPI, LangGraph). Decided with the owner.

## Users

One person, the owner, on their own Mac. They drop a short video, watch the analysis run, and read the result. A Fontys assessor sees the screens in the design document.

## Product Purpose

The Video Analyser turns a video of up to 60 seconds into one timeline Claude can read: shots, transcript, sounds, on-screen text and a summary. It is a learning proof of concept: every step should be visible and explainable.

## Positioning

Code measures every frame and sound sample exactly (cuts, loudness, silence, beats); Claude only interprets chosen frames, one call per shot, in parallel. The screen shows that split happening.

## Operating Context

Four views: drop a video and press Analyse; the workflow running live (four tools at once, merge, frames, one Claude call per shot, summary); the result (video, timeline tracks, transcript, shot list, summary, locations); past runs, including model comparisons (Opus everywhere vs Sonnet shots + Opus summary).

## Capabilities and Constraints

- Videos up to 60 s, stay on the Mac; only frames and text go to the Anthropic API.
- A shot answer that is rejected is retried once, then marked failed; the run continues.
- No camera movement field. Shot fields: location, subjects, action, framing, on-screen text, speaker.
- Example clip is not chosen yet: mockup content is illustrative.

## Brand Commitments

- Dark navy ground with green as the accent (owner's pinned palette).
- Minimal, luxurious, not AI slop.
- Finish reference named by the owner: reactbits.dev.

## Evidence on Hand

None yet: no real run exists. All content in mockups is synthetic and must be labelled as an example.

## Product Principles

- Show the mechanism: the steps and their parallelism are part of the product, not hidden.
- Code owns time; every timestamp on screen comes from code.
- Learning first: simple enough to explain every element.
