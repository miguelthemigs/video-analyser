# Personal Leadership: strengths, weaknesses, and how I grew

## I ask for feedback at every step

**Li, on the research question.** My first question asked whether I could build a video analyser
"from scratch" that works "as well as Gemini". Li said it was too ambitious and not measurable, and
that "from scratch" did not match how I would really build it. I agreed and explained what I meant.
I don't train my own models. I use existing parts: ffmpeg for cuts, Parakeet for speech, PANNs for
sounds, librosa for beats and Claude to describe each shot. My own work is the orchestration: what
runs first, what runs at the same time, and how the results are merged onto one timeline. I proposed
keeping Gemini only as a reference to compare against.

Li then pointed out that "compare to Gemini" was still vague, and named four things I could compare:
completeness, temporal accuracy, editing usefulness and overall understanding. I took Li's
recommended question and made those four the scoring of the whole comparison. That turned the
answer from an opinion into numbers. My analyser is clearly better on timing (9.0 against 4.1 out of
10) and editing usefulness (9.0 against 5.4). There is no clear difference on completeness and
understanding.

**Ruud, on the plan.** He recommended a proof of concept with Mistral's embedding model as an extra
comparison. It was outside what I knew, and that is why I did it.

## My strength: I work efficiently, with a method

My strength has not changed, and this project tested it on my own. I researched first and wrote a
second version after Li's feedback. Then I wrote the requirements, designed the architecture and
the screens, and planned the build in three parts: Measure, Describe and Compare with Gemini. Each
part ended with a comparison and a short report.

Two habits made the method stronger this time:

- I wrote down what I expected before each comparison ran, so a result could not be bent
  afterwards.
- The right answers were built by code (clips with cuts, words and sounds placed at known frames),
  not by me labelling clips by hand.

Because choices were measured, not guessed, little had to be redone. One Claude call for all shots
was 31% cheaper than one call per shot. Sonnet was 44% cheaper than Opus for the shots. Neither
showed a clear loss in quality.

## My weakness: I had no practice with embedding models

I had never worked with embeddings: turning a picture or a video into a list of numbers, storing
reference clips, and finding the closest one. When Ruud suggested Mistral, I did not know whether
it fitted my project or how to test it fairly.

I took it on with the same method:

- **Research first:** which Mistral model embeds video (Mistral Multimodal Embed: 16 frames in, 1,024
  numbers out), that it runs on my laptop for free, and what its data terms are.
- **Pass marks first:** written down before the run.
- **A fair test:** 140 clips built by code with known properties. Each clip was matched against
  references made from *other* pictures, so a match had to come from the property, not the picture.
- **Something to beat:** Mistral against another embedding model (SigLIP 2) and against a plain
  measurement with no AI.

Running it taught me what an embedding can and cannot do:

- **Content** (bike, surf, cartoon, meeting): every method was perfect, so this test was too easy to
  tell them apart.
- **Camera movement:** every embedding was at chance (Mistral 0.32). A plain optical-flow
  measurement got 0.88.
- **Colour look:** a simple colour histogram beat Mistral's video vector (0.83 against 0.65).

Three of four pass marks failed, so I did not adopt it. An embedding describes *what* is in a
picture, not *how* it was filmed. I now know where it fits (searching past videos by content) and
where a measurement does the job better. Reading about embeddings would not have taught me that.
Testing one honestly did.

## In the group

On NSE Insights I used the same method for two user stories, each with its own realisation
document:

- **US3, the tone of each sub-theme.** Every student comment is labelled positive, negative, both or
  neither. A mixed comment counts on both sides, and a comment without a label is shown as unrated,
  never silently as neutral. The QA officer can filter the comments by tone. The work came with 15
  backend tests, 7 dashboard tests and 4 browser tests.
- **US6, same filters, same themes.** First I showed the problem with evidence: three AI runs on the
  same 6 comments gave three different lists of sub-themes. I wrote down the two questions that
  shaped the fix and compared three options before choosing one: find the sub-themes once, on the
  whole survey, and only count them per filter. Five identical requests now give the same answer,
  byte for byte, and 12 of 12 checks passed in the user-test walkthrough.

US6 and the video analyser taught me the same lesson. Where code can give the exact answer
(counting comments, finding the frame of a cut), code does it. The AI does what only it can do:
describing and writing. The method works in a team as well.
