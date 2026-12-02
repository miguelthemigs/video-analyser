# Video Analyser: How We Grade

## Why this document exists

The Video Analyser turns a short video (up to 60 seconds) into one file that an AI editor can read:
where every shot starts and ends, every spoken word and when it is said, the music, sound effects
and silences, and a short description of each shot. Small tools on my Mac do the measuring; Claude
writes the descriptions.

While planning it, I had a list of choices to make. Should the analyser look at every frame, or at
one frame per second like Gemini does? Should Claude be called once per shot, or once for the whole
video? Is the expensive model worth it, or is the cheap one good enough?

When I showed the plan to Ruud, his feedback was simple: *how will you actually know that one
option is better than another?* "It looked better" is not an answer. So before building anything,
I wrote down how every choice would be judged. This document is that agreement.

## Where the right answers come from

To say whether a tool is right, I need to know the right answer first. The usual way is to watch
the test videos and write down every cut and every word by hand. I decided not to do that: it is
slow, and it is easy to get wrong.

Instead, **code builds the test clips, so it knows the answers before any tool runs.** It takes real,
openly licensed footage (a real meeting, sports clips, an animated film) and cuts it at frames it
chooses. It burns text into chosen shots, adds a computer voice saying known words at known moments,
and places beeps and silences where it wants them. The answers are written down at the same moment
the clip is made. For example, one clip has a cut at frame 50, a title card with three red squares,
and a voice saying "Hi, I'm Sofia", and the code knows all of it.

Two more rules follow from this. **No AI grades another AI**: every score is computed by plain
code that compares a tool's output with the known answers. And **the frame number is the clock**:
a video is 25 frames per second, and "on time" means within a few frames.

## How one option is judged against another

Every comparison follows the same steps.

**First, I write down what I expect, and commit it to git before running anything.** That includes
which clips, which single number decides, and what I think will happen. Git records the time, so it
is visible afterwards that the expectation came first and was not adjusted to fit the result.

**Then both options run on the same clips, and code scores each one, clip by clip.** On every clip,
the option that scores at least 5 points higher (out of 100) wins that clip; a smaller gap is a tie.

**An option only counts as clearly better if it wins enough clips that luck is an unlikely
explanation.** With 9 clips that differ, it must win at least 8; with 26, at least 18. (This is a
standard sign test.) Fewer than 5 differing clips is too few to say anything.

**Price matters too.** A clearly better option may cost up to twice as much. **If neither is clearly
better, the cheaper one wins**, because there is no proof the expensive one is worth it.

**Some limits apply whatever the score.** An option is out if it costs more than $0.70 per minute of
video, takes more than 3 minutes per minute of video, or fails on more than 5% of shots.

Finally, the result is written honestly: a tie is "no clear difference", never "the same", because
a small test can only show big differences.

## What is measured in each part

**Part 1 asks: did the measuring tools find things at the right moment?** If the clip has a cut at
frame 50, a tool that reports it at frame 50, 51 or 52 is right; one that reports frame 60 is late;
one that reports nothing has missed it; one that reports a cut where there is none has made a false
cut. One number, called F1, sums this up: it drops for both misses and false cuts (9 right and 1
false out of 10 gives 0.9). Speech is checked the same way: how many words were heard wrong (at
most 5 in 100 for a clear voice), whether each word starts on time, and whether words were made up
where nobody speaks.

**Part 2 asks: did Claude describe each shot correctly?** Claude fills in a short form for every
shot, and code compares it with what was built into the clip. For the title card above, Claude
should mention "red" and "three", copy "NEXT STOP" exactly, and say the speaker is a "voiceover";
the name "Sofia" should appear in the transcript. A close-up camera should be called a close-up, and
the bike footage should be described as a bike. The clip's score, called D, takes each kind of check
(framing, speaker, text, content), works out the share that was right, and averages those shares; a
shot Claude failed on counts as wrong on all of them.

**Part 3, which comes next, asks: is our analyser as good as Gemini?** Both systems' outputs are
scored by the same code against the same answers, on four questions from the research: how much of
what is in the clip was found, how much of it is at the right moment, whether an editor could work
from it (code asks it questions like "on which frame does the word *harbour* start?"), and whether
it understood what is in the clip. Cost and time are compared as well.

## How we keep ourselves honest

Nobody, person or AI, decides a result by looking at it. Code builds the answers, code scores, and
code applies the rule above. Each step leaves a trace: the answers have a fingerprint that is
committed to git, every expectation has a commit time, and every Claude call records what it cost.

So anyone can check the whole process with one command, `uv run va lab audit`. It confirms that the
answers have not changed since they were made, that every run started after its expectation was
committed, and how much Claude cost in total. On 2 December 2026 it passed for all 7 comparisons
(128 runs), with $15.03 spent.

There are limits to this. I worked with Claude Code, which wrote the expectations, the code and the
reports, so the real safeguards are the git history and the audit, which anyone can re-run. And
where I departed from the plan, the results document says so instead of hiding it: one small check
of a tool before its expectation was written, the cost limits added to the decision code after the
first runs, and going 3 cents over the $15 budget.

## What happened when we used it

The rule did what Ruud asked for: it decided things I would otherwise have decided by feel. It
confirmed that looking at every frame finds cuts far better than one frame per second (26 clips out
of 26). It ruled out sending Claude one frame per second, because too many short shots got no frame
at all. And twice it chose the cheaper option, because the expensive one was never *clearly*
better, which is why the analyser now uses one call for the whole video with Sonnet. The details
are in *Results and Decisions*.
