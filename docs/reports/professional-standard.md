# Professional standard: how I work

## My method

I use the same method for every piece of work, with Claude Code and its Superpowers skills as my
tools. The rule behind it: nothing gets built before I can see it.

```
Research → Brainstorm → Design: the architecture and every screen
   → Plan in small tasks → Build and test task by task → Compare → Report
```

- **Brainstorm before deciding.** I weigh the options, choose one and write down why.
- **Design before code.** I want to see the architecture and the screens, failure screens included,
  before there is a plan.
- **Plan in small tasks.** Each one is built and tested on its own, and I stop for a go-ahead after
  each.
- **Expectation first.** I write down what I expect before every comparison runs, so a result can't
  be bent afterwards.
- **Every decision is written down** with its reason and the numbers behind it, including the ones I
  reversed.
- **Reports are written for their reader**, a teacher or a stakeholder, not for me.

## Individually: the Video Analyser

After the AI Director, I took on a new challenge on my own: a tool that turns any short video (up
to 60 seconds) into one timeline that Claude can read. It holds a summary, the transcript, a shot
list, the sounds and one merged timeline.

| Part of the outcome | What I did |
|---|---|
| Project goals | A main research question, rewritten after Li's feedback into something measurable: an orchestrated set of AI models that builds a timeline, compared with Gemini |
| Applied research | How a machine watches a video, 14 candidate tools narrowed to 6, and how to compare fairly with Gemini (Analysing). Version 2 came after feedback |
| Stakeholders | Me as owner, the Fontys assessor and the editing step that comes next (Delivery 2), named in the requirements; teacher feedback from Li and Ruud along the way |
| Advice | Requirements and advice: the tools (from 14 to 6), the workflow, and what not to build (no agent loop, no planner), each with a reason (Advising) |
| Design | The architecture (C4 levels 1 to 3, the workflow) and four screens, including what happens when a step fails |
| Decisions | Every choice measured, not guessed: TransNetV2 for cuts, first/middle/last frame per shot, one Claude call for all shots (31% cheaper), Sonnet for shots (44% cheaper), Mistral embeddings not adopted |
| Reports | A grading document, Results and Decisions, How It Was Built, and the architecture document |

## Feedback changed the plan, and the method held

**Li, on the research question.** My first question asked whether I could build a video analyser
"from scratch" that works "as well as Gemini". Li said it was too ambitious and not measurable, and
named four things to compare: completeness, timing, editing usefulness and overall understanding. I
made those four the scoring of the whole comparison. The result: my analyser is clearly better on
timing (9.0 against 4.1) and editing usefulness (9.0 against 5.4), with no clear difference on the
other two.

**Ruud, on the plan.** Before I built anything, he asked for two things: a grading document (how
results are compared and when one option counts as better) and a proof of concept with Mistral's
embedding model. I ran the same method on both:

- **Grading first.** The right answers come from code: clips built with cuts, words and sounds
  placed at known frames. Nobody labels clips by hand, and no AI grades another AI.
- **Mistral, tested honestly.** I set the pass marks before the run. It used 140 clips built by code,
  and Mistral had to beat another embedding model and a plain measurement. Three of four pass marks
  failed, so I did not adopt it. A plain optical-flow measurement beat every embedding on camera
  movement.

**Built in three parts** (Measure, Describe, Compare with Gemini). Each part ended with a comparison
and a short report: 96 tests, 91 Claude runs within a $15 budget, and the four screens tested end to
end in the browser.

## In the team: NSE Insights

The method worked in the group as well. I used it for two user stories, each with its own
realisation document:

- **US3, the tone of each sub-theme.** Every comment is labelled positive, negative, both or
  neither, and a comment without a label shows as unrated, never quietly as neutral. The QA officer
  can filter by tone. It came with 15 backend tests, 7 dashboard tests and 4 browser tests.
- **US6, same filters, same themes.** First I showed the problem with evidence: three AI runs on the
  same 6 comments gave three different sets of sub-themes. I compared three options and chose one:
  find the sub-themes once, on the whole survey, and only count them per filter. Five identical
  requests now give the same answer byte for byte, and 12 of 12 checks passed in the user-test
  walkthrough.

**I kept track of everything.** Every step of my work is in the commits, and every task is on the
team's Trello board. Anyone in the group could see what I was doing, what was done and what came
next.

US6 and the video analyser taught me the same lesson. Where code can give the exact answer (counting
comments, finding the frame of a cut), code does it. The AI does what only it can do: describing and
writing.

## Why it works

The design and the plan take the guessing out of the build. Writing my expectation down before each
comparison takes the guessing out of the results. Because choices were measured, little had to be
redone: the cheaper setup cut Claude's cost per minute of video by 60% with no clear loss in
quality. The method works on my own and in a team.
