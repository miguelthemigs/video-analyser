// Generated from analyser/forms.py by analyser/typegen.py. Do not edit by hand.

export interface CallLog {
  step: string;
  model: string;
  input_tokens: number;
  output_tokens: number;
  images: number;
  cost_usd: number;
  seconds: number;
  attempt: number;
  error: string | null;
}

export interface FrameRange {
  id: string;
  start_frame: number;
  end_frame: number;
}

export interface Location {
  name: string;
  shot_ids: number[];
}

export interface LoudnessPoint {
  frame: number;
  lufs: number;
}

export interface RunSettings {
  arch: "a" | "b";
  frame_rule: "first-middle-last" | "one-per-second" | "every-frame";
  shot_model: string;
  summary_model: string;
}

export interface ShotDescription {
  shot_id: number;
  location: string;
  subjects: string;
  action: string;
  framing: "close-up" | "medium" | "wide";
  text_on_screen: string[];
  speaker: "voiceover" | "on-screen person" | "nobody";
}

export interface ShotResult {
  shot_id: number;
  start_frame: number;
  end_frame: number;
  description: ShotDescription | null;
  status: "ok" | "failed";
  attempts: number;
  failure: string | null;
  frames: number[];
}

export interface SoundTag {
  id: string;
  label: string;
  kind: "music" | "effect";
  start_frame: number;
  end_frame: number;
  score: number;
}

export interface StepLog {
  step: string;
  seconds: number;
  note: string;
  started_s: number;
}

export interface Structure {
  beginning: number[];
  middle: number[];
  end: number[];
}

export interface SummaryForm {
  summary: string;
  structure: Structure;
  locations: Location[];
}

export interface Timeline {
  video: TimelineVideo;
  settings: RunSettings;
  summary: SummaryForm | null;
  summary_status: "ok" | "failed" | "skipped";
  shots: ShotResult[];
  transcript: TranscriptWord[];
  audio: TimelineAudio;
  run: TimelineRun;
}

export interface TimelineAudio {
  music: SoundTag[];
  effects: SoundTag[];
  silences: FrameRange[];
  black: FrameRange[];
  loudness: LoudnessPoint[];
  beats: number[];
  tempo_bpm: number;
}

export interface TimelineRun {
  steps: StepLog[];
  calls: CallLog[];
  total_cost_usd: number;
  total_seconds: number;
}

export interface TimelineVideo {
  file: string;
  frames: number;
  length_s: number;
  frame_rate: string;
  width: number;
  height: number;
}

export interface TranscriptWord {
  id: string;
  text: string;
  start_frame: number;
  end_frame: number;
  sentence: number;
  shots: number[];
  crosses_cut: boolean;
}
