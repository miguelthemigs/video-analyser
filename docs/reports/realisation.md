# Video Analyser: How It Was Built

## TL;DR

The Video Analyser turns a short video (up to 60 s) into one file, `timeline.json`, that an AI editor
can read: every shot, every word with its time, the sounds, and a description of each shot. It was
built in one pass, step by step, and every choice along the way was settled by a graded comparison
(see *How We Grade*), not by feel.

| Decision | Chosen | Why |
|---|---|---|
| How cuts are found | every frame, on the Mac, with **TransNetV2** | 26 of 26 clips beat 1 frame per second; TransNetV2 beat ffmpeg's detector |
| Which frames Claude sees | **first, middle, last** of each shot | 1 per second left 14% of shots unseen; every frame cost 1.6× for nothing |
| How Claude is called | **one call for the whole video** | no clear quality difference; 31% cheaper |
| Which model | **Sonnet** for shots, Opus for the summary | no clear quality difference; 44% cheaper |
| Reference matching by embeddings | **not adopted** | plain measurement beat every embedding |

**Against Gemini** (Gemini 4 Carbon, 18 clips): our analyser is **clearly better on timing** (9.0 vs
4.1) and **editing usefulness** (9.0 vs 5.4); **no clear difference** on completeness and
understanding. Gemini costs about half as much per clip but takes 4× as long. On real footage, Gemini
found more sounds, but invented 10 cuts in a single continuous take.

## The starting point

The plan had three parts: **measure** (local tools), **describe** (Claude), **compare** (Gemini).
After Ruud's review, one thing came first: a written agreement on how every choice would be graded,
with answers that code builds, never a person and never an AI. Only then did the building start.

## Step 1: one clock for everything

A phone video often has a variable frame rate, so "frame 50" and "2.00 seconds" can disagree. The
first step, `prepare`, makes a constant-frame-rate copy so the frame number can be the only clock:

```python
# analyser/steps/prepare.py (simplified)
ffmpeg("-i", video, "-fps_mode", "cfr", "-r", "25/1", "video.mp4")   # constant frame rate
ffmpeg("-i", video, "-vn", "-ac", "1", "-ar", "32000", "audio.wav")  # one mono audio file
if duration > 60: raise StepFailed("prepare", "the limit is 60 s")
```

<div class="decision" markdown="1">
**Decision: the frame number is the only clock.** Every time in `timeline.json` is a frame number
counted by code; Claude never writes a time. *Tested:* on a 29.97 fps clip every cut found landed on
the exact frame.
</div>

## Step 2: five measuring tools at the same time

The tools that measure run on the Mac, side by side, in a LangGraph graph. Each writes its own file,
and `merge` waits for all five:

```python
# analyser/graph.py
for tool in ("cuts", "ffmpeg", "speech", "sounds", "beats"):
    g.add_edge("prepare", tool)                       # five branches start together
g.add_edge(["cuts", "ffmpeg", "speech", "sounds", "beats"], "merge")   # merge waits for all
```

| Tool | Finds |
|---|---|
| TransNetV2 | cuts (shot borders) |
| ffmpeg | silences, black frames, loudness |
| Parakeet | every spoken word, with its start frame |
| PANNs | music and sound effects |
| librosa | beats |

<div class="decision" markdown="1">
**Decision: look at every frame, not one per second.** Gemini looks at 1 frame per second, so we
tested that against every frame on 26 clips. Every frame won **26 of 26** (cut grade 9.4 vs 0.8). At
1 per second, 40 of 107 short action shots were never seen at all. Looking at every frame runs on the
Mac in 0.2 s, so it costs nothing.
</div>

<div class="decision" markdown="1">
**Decision: TransNetV2 replaces ffmpeg's cut detector.** ffmpeg's `scdet` missed every fade and
dissolve and saw a camera flash as two cuts. TransNetV2, a small model built for exactly this, won
6 clips to 0 (20 ties): on fast action, **168 of 173** cuts on the exact frame with no false cuts,
against 157 with 10 false. It takes 3 s per clip instead of 0.2 s, still free.
</div>

## Step 3: merge, with shots as the spine

`merge` turns the five lists into one timeline: the cuts make the shots, and every word, sound and
beat is placed in the shot it belongs to. A word inside a silence is dropped, because the speech
model sometimes invents words in silence.

<div class="decision" markdown="1">
**Fix found by testing: keep the edge words.** The first rule dropped a word when its *middle* fell in
a silence. But the speech model stretches a sentence's last word into the silence after it, so real
last words ("beach", "harbour") disappeared. Now a word is dropped only when **at least 80%** of it is
silent. Word errors on clear speech fell from 6% to 4%.
</div>

## Step 4: test clips that come with their answers

To grade anything, we needed clips whose answers are known. A builder program makes them from real,
openly licensed footage (a real meeting, sports clips, Big Buck Bunny) and writes the answer key while
it builds:

```python
# analyser/lab/build.py (simplified)
for piece in pieces:                    # e.g. 28 frames of kitesurf, 13 of bike, ...
    if frame > 0:
        answer_key.cuts.append(frame)   # the cut is exactly where we glue
    glue(piece); frame += piece.length
draw_text("NEXT STOP", frames=(194, 224)); answer_key.texts.append(("NEXT STOP", 194, 224))
paste_voice("Hi", at_frame=177);         answer_key.words.append(("Hi", 177))
```

<div class="decision" markdown="1">
**Bug caught before any comparison.** Joining pieces from different sources made ffmpeg restart its
frame counter, so a burned-in text landed on the wrong shot. A frame-count check on every clip and a
look at contact sheets caught it; every piece is now encoded the same way.
</div>

## Step 5: choose the frames Claude sees

Claude is paid per image, so it does not see every frame. For each shot, code picks the first, middle
and last frame, resizes them to fit 1280×720, and SigLIP 2 removes near-duplicates (a still shot
keeps one frame).

<div class="decision" markdown="1">
**Decision: three chosen frames per shot.** One frame per second left **17 of 121 shots** with no
frame at all (14%, over the 5% limit), so it is out. Every frame cost **1.6×** for the same grade.
Three chosen frames is the right point between the two.
</div>

## Step 6: Claude describes the shots

Claude fills a fixed form for each shot. The form has closed lists, so code can check every answer;
a wrong answer is asked once more, then marked `failed`, and the run goes on:

```python
# analyser/forms.py
class ShotDescription(BaseModel):
    shot_id: int
    location: str
    subjects: str
    action: str
    framing: Literal["close-up", "medium", "wide"]
    text_on_screen: list[str]
    speaker: Literal["voiceover", "on-screen person", "nobody"]

# analyser/steps/describe_shot.py
def check_shot(desc, expected_id):          # a rule in code, not another AI
    if desc.shot_id != expected_id: return "wrong shot id"
    if not desc.action.strip():     return "empty action"
```

### What Claude actually sees: one clip, start to finish

Claude never watches the video and never hears the audio. It looks at **a few still frames** and
**reads text that the local tools wrote**. Here is everything that happens to one real 20-second clip
(`action-02`: sports footage, a title card with two red squares and "NEXT STOP", a voice saying
"Hi, I'm Maria, and this is the north beach").

**1. The local tools measure first** (on the Mac, free):

| Tool | What it wrote down for this clip |
|---|---|
| TransNetV2 | 19 cuts, so **20 shots** |
| Parakeet | the words *"Hi I'm Maria and this is the North"*, each with its frame |
| PANNs | sounds: *"Telephone dialing"* at frame 160 |

**2. Code picks the still frames.** First, middle and last frame of each shot, near-duplicates
removed, resized. The title card does not move, so it keeps **1** frame; a moving shot keeps up to 3.
For the whole clip: **34 images for 20 shots**.

**3. Call 1: the shots (Sonnet).** One request, with every shot's frames and, as text, what was said
and heard in that shot:

```text
Shot 9 (2 frames):   [image] [image]
Shot 10 (1 frame):   [image]                       <- the title card
...
Shot 9.   Words spoken in this shot: Hi I'm
          Sounds: Telephone dialing
Shot 10.  Words spoken in this shot: I'm Maria and
          Sounds: (none detected)
```

What Claude sent back for shot 10, one form per shot, checked by code:

```json
{ "shot_id": 10, "location": "plain dark title card",
  "subjects": "two red squares above white text on a dark background",
  "action": "A static title card is shown.", "framing": "close-up",
  "text_on_screen": ["NEXT STOP"], "speaker": "voiceover" }
```

**4. Call 2: the summary (Opus). Text only, no images.** Opus reads every shot form, the words and
the sounds:

```text
shot 1: location: open bay with forested hills; subjects: one kitesurfer ...
shot 2: location: grassy dirt bike trail; subjects: first-person mountain bike ...
...
What is said: Hi I'm Maria and this is the North
Sounds: Telephone, Telephone dialing
```

and writes the summary:

> *"A fast-cut action sports montage that intercuts four settings: kitesurfers ... surfers ...
> first-person mountain biking ... and a street skate ramp event ... A 'NEXT STOP' title card appears
> partway through, and a voiceover says, 'Hi I'm Maria and this is the North.'"*

**5. Code builds `timeline.json`.** Every time in it comes from the local tools, never from Claude.

| | Call 1: shots | Call 2: summary |
|---|---|---|
| Model | Sonnet | Opus |
| Sees images? | **yes**, 34 still frames | **no**, text only |
| Hears audio? | **no**, it reads Parakeet's words and PANNs' sounds | no |
| Gives back | one form per shot | summary, structure, locations |

This also explains the main weakness: Claude cannot *hear* who speaks. It reads "words spoken in this
shot" next to a picture, and when the people in that picture are a few pixels tall, it guesses
"voiceover".

### Two ways to call Claude: per shot (B) or the whole video (A)

The difference is **what one request to Claude contains**. For the same 20-shot clip:

**B: one call per shot.** 20 small requests, sent at the same time. Each one looks like this:

```text
INSTRUCTIONS: "You describe one shot of a short video. You see frames from this
               shot only ... Fill the form for this shot."
[image] [image]                                   <- shot 9's frames only
Shot 9.  Words spoken in this shot: Hi I'm
         Sounds: Telephone dialing
-> Claude answers: 1 form (shot 9)
```

...then the same again for shot 10, shot 11, and so on: **20 requests, 20 answers.**

**A: one call for the whole video.** 1 big request:

```text
INSTRUCTIONS: "You describe every shot of a short video. For each shot you see a
               label 'Shot <id>' followed by its frames ... Fill one form per shot."
Shot 1 (2 frames):  [image] [image]
Shot 2 (3 frames):  [image] [image] [image]
...
Shot 20 (1 frame):  [image]                       <- all 34 frames in one request
What is said and heard per shot:
Shot 9.  Words spoken in this shot: Hi I'm  ...  (all 20 shots listed)
-> Claude answers: 20 forms at once
```

Both get exactly the same frames and the same words. Only the packaging differs. One flag switches
between them:

```python
# analyser/graph.py
def route_describe(state):
    if state["settings"]["arch"] == "a":
        return "describe_all"                        # A: one node, one request
    return [Send("describe_shot", {"shot": shot})    # B: one job per shot, run in parallel
            for shot in state["shots"]]
```

```python
# B: analyser/steps/describe_shot.py  (runs 20 times, one shot each)
content = [image(f) for f in shot.frames] + [text(shot_words_and_sounds)]
form = ask(claude, PROMPT_ONE_SHOT, content, form=ShotDescription)     # 1 form back

# A: analyser/steps/describe_all.py   (runs once, all shots)
for s in shots:
    content += [text(f"Shot {s.id}:")] + [image(f) for f in s.frames]
content += [text(words_and_sounds_of_every_shot)]
form = ask(claude, PROMPT_ALL_SHOTS, content, form=AllShotsForm)   # 20 forms back
```

| | B: per shot | A: whole video |
|---|---|---|
| Requests per video | one per shot (20) | 1 |
| Instructions sent | 20 times | once |
| Claude's attention | one shot at a time | spread over all shots |
| Cost per clip | $0.21 | **$0.14** (31% cheaper) |
| Mistakes on 18 clips | **10** | 17 |

**So A is not better, it is cheaper.** It makes a few more mistakes, all of one kind (tiny people in
far-away shots), but costs a third less. The decision below explains why that trade was taken.

<div class="decision" markdown="1">
**Decision: one Claude call for the whole video (A), not one per shot (B).**

*What happened.* On **15 of the 18 clips** A and B got exactly the same marks. The **3 clips B won**
are all podcast clips, and A lost them for one reason only: in the **wide room shots** (the camera
that films the whole meeting table, 352×288, where each person is a few pixels tall) A said
*"voiceover"* while one of the people on screen was talking. That happened 7 times. Everything else
(texts, colours, counts, names, framing) both got right.

*Why.* B looks at one shot at a time, with that shot's words next to its frames, so it connects the
voice to a tiny person at the table. A sees every shot in one long request and, when it cannot see
who is talking, assumes the voice comes from off screen.

*Why A still wins.* 3 clip wins out of 18 is too few to say B is *clearly* better, and A costs
**31% less**. So by the rule set before the test, A wins. Over all 18 clips: B made 10 mistakes,
A made 17. A is also a little slower (20 s against 14 s per clip).
</div>

<div class="decision" markdown="1">
**Decision: Sonnet, not Opus, for the shots.**

*What happened.* On **14 of the 18 clips** Opus and Sonnet got exactly the same marks. Opus won
**4 clips**:

- **3 podcast clips:** the same wide-room-shot problem as above. Sonnet said *"voiceover"* 7 times
  when a tiny person at the table was speaking; Opus got them right.
- **1 action clip:** Sonnet missed the small lower-third text *"LIVE CAM 2"*. With only two texts
  in that clip, one miss halves the text score, so the clip grade fell from 9.5 to 7.9.

*Why Sonnet still wins.* 4 clip wins out of 18 is not enough to call Opus clearly better, and Sonnet
costs **44% less**. Over all 18 clips: Opus made 10 mistakes, Sonnet 18.

*What we get together.* A + Sonnet costs **$0.27 per minute** of video instead of $0.68, and fast-cut
action drops under the $0.70 limit. The price is those extra mistakes: on 17 clips 13 more, 9 of
them on the tiny people in wide room shots. For footage where that matters, **B + Opus stays
available as the quality mode** (`--arch b --shot-model claude-opus-5-5`).
</div>

## Step 7: the summary and the final file

A last Claude call (Opus) reads all the shot forms, the words and the sounds, as text only, and
writes the summary. `end` puts everything into `timeline.json`:

```json
{ "video": {"frames": 515, "frame_rate": "25/1"},
  "summary": {"summary": "A fast-cut action-sports montage ...", "structure": {...}},
  "shots": [{"shot_id": 10, "start_frame": 194, "end_frame": 224,
             "description": {"subjects": "two red squares ...",
                             "text_on_screen": ["NEXT STOP"]}}],
  "transcript": [{"id": "w1", "text": "Hi", "start_frame": 168, "shots": [9]}],
  "run": {"total_cost_usd": 0.14, "total_seconds": 31.9} }
```

<div class="page-break"></div>

## Side experiment: Mistral embeddings

**What it is.** An *embedding* turns a picture or a video into a list of 1,024 numbers, so that
similar things get similar numbers. You can then find "the closest" video by comparing the numbers,
the way a search engine finds the closest text. Mistral's new model, **Mistral Multimodal Embed**
(Apache 2.0, released 30 Nov 2026), does this for whole videos: it reads 16 frames in order.

**Ruud's idea.** Keep a few reference clips (a camera move you want, a colour look you want), turn
them into numbers, and for a new clip find the closest reference: "this shot is close to a slow zoom
in". The question for us: **can it tell what a video looks like and how it was filmed, better than
what we already have?**

**How it was set up.** Everything ran on the Mac, for free; nothing was sent to Mistral.

| Set | How the clips were made | Clips | The property to find |
|---|---|---|---|
| What is shown | 4-second pieces of our footage | 30 | bike, surf, skate, kite, cartoon, meeting |
| Camera move | ffmpeg moves a virtual camera over 10 stills | 50 | static, pan left, pan right, zoom in, zoom out |
| Colour look | ffmpeg filters on the same 10 stills | 60 | neutral, black and white, sepia, warm, cool, high contrast |

<div class="diagram">FIG:embed-clips</div>

**The trick that keeps it honest: never compare a clip with its own picture.**

Each of the 10 stills was turned into all 5 camera moves. So the surf still exists as *surf static*,
*surf pan left*, *surf pan right*, *surf zoom in* and *surf zoom out*. Those five clips show the same
waves, so any model finds them very similar, whatever the camera does.

Suppose we test *surf zoom in* and let it be compared with everything:

| Compared with | Closest match | What it proves |
|---|---|---|
| all clips, including the other surf clips | *surf static* (same waves) | nothing: it matched the **picture**, not the move |
| only clips made from the **other 9 stills** | e.g. *bike zoom in* | the model saw the **zoom**: a bike and a wave look nothing alike |

So every clip is compared only with clips made from *other* stills. The only thing it can then have
in common with the right answer is the camera move (or, in the colour test, the colour look). A model
that just recognises pictures falls to chance, which is what happened.

**Four ways of turning a clip into numbers** were compared, all scored by the same code:

```python
# analyser/lab/embed_poc.py (simplified)
frames = sixteen_evenly_spaced_frames(clip)
mistral_video = model.get_video_features([frames])        # Mistral: the whole clip, in order
mistral_image = model.get_image_features(frames).mean()   # Mistral: per frame, averaged
siglip        = siglip2.get_image_features(frames).mean() # what the analyser already uses
measured      = optical_flow(frames) or colour_histogram(frames)   # plain measurement, no AI

closest = max(references_from_other_stills, key=lambda ref: similarity(clip, ref))
right   = closest.property == clip.property               # e.g. both "zoom in"
```

<div class="diagram">FIG:embed-results</div>

**How the grade is made.** Each method takes the same test, clip by clip:

1. **Embed:** the method turns every clip into its list of numbers (its fingerprint).
2. **Search:** for one test clip, e.g. *surf zoom in*, find the clip with the closest fingerprint,
   only among clips made from the other 9 stills.
3. **Check:** does that closest clip have the same property? *bike zoom in* → **right** ✓;
   *bike pan left* → **wrong** ✗.
4. **Grade:** the share of test clips that were right, × 10.

Example, camera moves (50 clips): Mistral's video model was right on **16** of 50 → **3.2**;
optical flow on **44** of 50 → **8.8**. With 5 camera moves, blind guessing would be right 1 time in 5,
a grade of **2**. So a grade near 2 means the method did not see the camera move at all.

**What happened.**

- **What is shown:** every method got every clip right (10 / 10). Too easy to separate them.
- **Camera move:** every embedding, Mistral's video model included, scored about 3 / 10, barely above blind guessing (2).
  Plain optical flow, which just measures how the pixels move, got **8.8 / 10**, and told zoom in
  from zoom out every time; Mistral's video model did that half the time, a coin flip.
- **Colour look:** Mistral's *image* average did best (9.0), but its *video* model (6.5) lost to a
  simple colour histogram (8.3).
- **Speed:** 1.5 s per clip on the Mac. Fine.

<div class="decision" markdown="1">
**Decision: Mistral embeddings are not adopted.** Three of the four marks set before the test failed.
Embeddings describe *what* is in a picture, not *how* it was filmed. For Ruud's reference matching,
a plain measurement does it better and for free: optical flow for camera moves, a colour histogram
for looks. Embeddings stay a candidate for one thing only: searching a library of past videos by
what is in them.
</div>

<div class="page-break"></div>

## Step 8: the comparison with Gemini

The research question: *to what extent does this analyser match Gemini?* Gemini gets the whole clip
(it looks at 1 frame per second) and is asked for the same outputs: shots with times and the same
form, every word with its time, sounds, a summary. Its times come back in seconds and code turns them
into frames. Then the same grader scores both against the same answer key.

```python
# analyser/lab/gemini.py (simplified)
f = client.files.upload(file="clip.mp4")
answer = client.models.generate_content(
    model="gemini-4-carbon", contents=[f, PROMPT],
    config={"response_schema": GeminiAnswer})        # the same form as ours
frame = round(answer.shots[1].start_s * 25)          # seconds -> frames, by code
```

### The four criteria, and how each is graded

The four criteria come from the research question. Each answers one thing an editor cares about.
For every clip, code compares each system's output with the answer key and gives a grade out of 10.

| Criterion | What it asks | How code grades it |
|---|---|---|
| **Completeness** | Did it find everything that is in the clip? | For each kind of thing (cuts, words, texts, sounds): the share found, *anywhere within 1 second*. Then the average. |
| **Temporal accuracy** | Of what it found, is it at the right moment? | Of the things found: the share on the exact moment (a cut within 2 frames, a word within 3-5). Then the average. |
| **Editing usefulness** | Could an editor cut on it directly? | The average of: no broken items (an end before its start), shots that cover the video with no gaps or overlaps, and editing questions code asks, such as *"on which frame does the word harbour start?"* or *"which shots are shorter than 1 second?"* |
| **Understanding** | Did it get *what* is in the clip? | The same description checks as in Step 6: the right colour and count, the text, the speaker, the shot type. |

**One clip worked out (`action-02`).** 21 real cuts, 9 spoken words, 2 texts, 2 sound effects.

*Noticed* is not the same as *on time*. Example: the real cut is at frame 108. Gemini said frame
118, so it noticed the cut but put it 10 frames (0.4 s) late. That counts for completeness, not for
temporal accuracy. Of Gemini's 13 noticed cuts, only one (frame 390) was on the exact frame; the
others were 3 to 17 frames off.

| | Ours | Gemini |
|---|---|---|
| Real cuts it noticed (even if a bit early or late) | 19 of 21 | 13 of 21 |
| Of the cuts it noticed, how many at the exact moment (within 2 frames) | **all 19** | **only 1** |
| Words heard | 8 of 9 | 7 of 9 |
| Texts found | 2 of 2 | 2 of 2 |
| Sound effects found | 1 of 2 | **2 of 2** |
| **Completeness** (average of the found-shares) | 8.2 | 8.5 |
| **Temporal accuracy** (average of the on-time shares) | **8.1** | 4.7 |

So on this clip Gemini found slightly more overall (completeness), but almost none of its cuts were
on the right frame (temporal accuracy). Then the clip-by-clip rule from *How We Grade* decides each
criterion over all 18 clips: a system is **clearly better** only if it wins enough clips.

### The results on all 18 clips (grades out of 10)

| Criterion | Plain question | Ours | Gemini | Clip wins | Verdict |
|---|---|---|---|---|---|
| **Completeness** | how much of what is in the clip was found? | 9.2 | 9.0 | 6-1, 11 ties | no clear difference |
| **Temporal accuracy** | of what was found, how much is at the right moment? | **9.0** | 4.1 | **18-0** | **ours better** |
| **Editing usefulness** | can an editor work from it? | **9.0** | 5.4 | **13-2** | **ours better** |
| **Understanding** | did it get what is in the clip? | 9.3 | 9.5 | 3-6, 9 ties | no clear difference |
| Cost per clip | | $0.08 | **$0.04** | | Gemini cheaper |
| Time per clip | | **19 s** | 81 s | | ours faster |

**Why.** Gemini sees one frame per second, so its cuts land on or near whole seconds: only **22%** of
the cuts it found were on the right frame (ours 100%), typically 8 frames off. On fast action it
found 79 of 108 cuts at all (ours 105). Its word times are about twice as far off (4 frames against 2). Its shots
tiled the video on only 8 of 18 clips (gaps or overlaps), which hurts editing. On *what* is in the
clip it is as good as ours: better on the podcast's wide room shots (who speaks, how many people),
worse on fast action.

**Points** (cuts, all clips): ours found **41** real cuts Gemini missed; Gemini found **3** we missed
and invented **18**; ours invented none. Points: ours +41, Gemini −15.

<div class="decision" markdown="1">
**Answer to the research question.** Our analyser matches Gemini on *what* is in a video and beats it
clearly on *when* things happen, which is what an editor needs (a cut on the exact frame, a word on
the right frame). Gemini is about half the price and needs no local tools, but is 4× slower and its
timeline cannot be cut on directly.
</div>

<div class="page-break"></div>

### Reality check on real labelled videos

The answers come from the datasets' own labels, not from us. 2 clips each: a reality check, too few for a verdict.

| Clip | Answer key | Ours | Gemini |
|---|---|---|---|
| BBC Planet Earth, episode 1 | 4 real cuts (BBC labels) | 4 of 4, exact frame | 3 found, 1 on the exact frame |
| BBC Planet Earth, episode 2 | 4 real cuts | 4 of 4, exact frame | 4 found, 1 on the exact frame |
| Perception Test phone video 1 | single take, 8 sound events | **0 false cuts**; 3 of 8 sounds | **10 invented cuts**; **7 of 8** sounds |
| Perception Test phone video 2 | single take, 10 sound events | 0 false cuts; 3 of 10 sounds | 0 false cuts; **8 of 10** sounds |

On real footage our cut finder held up (8 of 8 exact). Gemini split one continuous take into a new
"shot" for every action. But Gemini found far more real sounds (15 of 18 against our 6): our sound
tool is the weakest part of the analyser.

<div class="page-break"></div>

## All results in one place

### Finding cuts

| Compared | Clips | Result | Decided |
|---|---|---|---|
| Every frame vs 1 per second | 26 | won 26 of 26 | **every frame** |
| TransNetV2 vs ffmpeg | 26 | won 6, lost 0 | **TransNetV2** |

### What Claude sees and how it is called

| Compared | Clips | Result | Decided |
|---|---|---|---|
| 3 chosen frames vs 1 per second | 9 | 1 per second fails 14% of shots | **3 chosen** |
| 3 chosen frames vs every frame | 2 | same grade, 1.6× the price | **3 chosen** |
| One call per shot (B) vs one call (A) | 18 | 3-0, 15 ties | **A** (31% cheaper) |
| Opus vs Sonnet | 18 | 4-0, 14 ties | **Sonnet** (44% cheaper) |

<div class="diagram">FIG:price-quality</div>

*Price against quality on the same 17 clips. Up and left is better.*

### Our analyser vs Gemini

| Criterion | Clips | Ours | Gemini | Decided |
|---|---|---|---|---|
| Timing | 18 | 9.0 | 4.1 | **ours** (18-0) |
| Editing usefulness | 18 | 9.0 | 5.4 | **ours** (13-2) |
| Completeness | 18 | 9.2 | 9.0 | no clear difference |
| Understanding | 18 | 9.3 | 9.5 | no clear difference |

### Side experiment

| Compared | Clips | Result | Decided |
|---|---|---|---|
| Mistral embeddings vs plain measurement (camera moves) | 140 | right 32% vs 88% | **measurement**; Mistral not adopted |


## Problems found along the way

| Problem | What was done |
|---|---|
| Homebrew belonged to another user; ffmpeg could not be installed | ffmpeg from conda-forge, in the user's folder |
| ffmpeg restarted its frame counter when joining clips | every piece encoded the same way; frame counts checked |
| The speech model writes "7" for "seven" and starts first words early | the word check accepts both forms; merge keeps edge words |
| Every-frame extraction ran ffmpeg out of memory | frames selected as ranges |
| The first decision script left out the cost and failure limits | added before deciding; it changed one verdict |
| The test clips were too easy: almost every setting scored 9.5-10 | harder clips built; still mostly ties, which is why the cheaper options won |

## Next

1. **Sounds**: Gemini found 15 of 18 real sounds, ours 6. Test a better local sound tool, or ask
   Claude about sounds from the audio.
2. **Harder description tests** (small objects, counts, actions), with more real labelled footage.
3. The **wide room shots** on the podcast: send Claude a sharper frame, or use B + Opus there.
4. The **server and the four screens**.
