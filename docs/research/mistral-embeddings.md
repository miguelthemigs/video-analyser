# Mistral multimodal embeddings: can the analyser use them?

**Result (2 Dec 2026, see *Results and Decisions*):** the proof of concept ran locally on 140 clips. 3 of 4 pass marks failed: camera movement was at chance for every embedding (a plain optical-flow measurement got 0.88), and colour lost to a histogram. Not adopted.

Research note, 1 December 2026. Nothing was installed or run and no paid API was called. Every fact
has its source URL. Anything the official pages do not say is marked **unconfirmed**.

## Answer first

1. **Yes, it can be done.** Mistral released **Mistral Multimodal Embed, also called Clipstral** (v1.0, 30 Nov 2026). It puts text, images and **video** in one 1,024-number space. Video input is confirmed by the model card and the Hugging Face page.
2. **How:** run it **on the Mac**. The weights are open (Apache 2.0, `mistralai/Mistral-Multimodal-Embed`). A video goes in as 16 evenly spaced frames. Retrieval is our own code: dot products over a numpy array.
3. **Cost:** $0 per clip, because it runs locally. The docs give **no hosted API model ID and no price** for Clipstral, so calling it through Mistral's API is **unconfirmed**. The text model `mistral-embed` costs $0.10 per million tokens, which is under $0.001 per video if it embeds our shot descriptions.
4. **Data:** a local run sends nothing anywhere. For any Mistral API use, the facts are: the API is opted out of training by default, with a toggle to check; zero data retention is available on request; and an EU endpoint keeps processing in the EU. Details are in §4.
5. **The catch:** Clipstral is built for *what* is in a picture (content search, classification). The supervisor's examples (camera movement, colour look) are about *how it was filmed*. The Requirements dropped that, and it is not what the model is reported to be good at. The proof of concept below tests both and decides in code.

## 1. Which Mistral models embed what

| Model | ID | Embeds | Released | Status | Where it runs |
|---|---|---|---|---|---|
| **Mistral Multimodal Embed ("Clipstral")** | No API ID published. Hugging Face: `mistralai/Mistral-Multimodal-Embed` | Text, images, **video** (16 frames). No audio. | 30 Nov 2026 | "GA" on the model card | Locally (open weights). Hosted API **unconfirmed** |
| Mistral Embed | `mistral-embed` (`mistral-embed-2312`) | Text only, 8K context, 1,024 dims | v23.12 | GA | API only |
| Codestral Embed | `codestral-embed-2505` | Code and text | v25.05 | GA | API only |

Sources:
[announcement](https://mistral.ai/news/mistral-multimodal-embed/),
[model card](https://docs.mistral.ai/models/model-cards/mistral-multimodal-embed),
[Hugging Face](https://huggingface.co/mistralai/Mistral-Multimodal-Embed),
[paper, arXiv 2611.40240](https://arxiv.org/abs/2611.40240),
[models overview](https://docs.mistral.ai/getting-started/models/models_overview/),
[mistral-embed card](https://docs.mistral.ai/models/model-cards/mistral-embed-23-12).

What is confirmed about Clipstral:

- **Size:** 1.24 B parameters: a vision encoder (409 M), a video encoder (50 M) and a text encoder (783 M).
- **Video:** each of 16 frames goes through the vision encoder. A small 4-layer spatio-temporal encoder then looks across all frames. "Frame order matters" (Hugging Face). It was trained on clips "up to about one minute, represented by 16 frames", which fits our ≤ 60 s rule.
- **Output:** one L2-normalised 1,024-number vector per text, image or video. A dot product is the cosine similarity. There are no shorter output sizes.
- **Images and frames:** native resolution and aspect ratio; 448 px long side by default; the video example uses 224 px.
- **Text:** "no fixed context limit", multilingual (36 languages tested).
- **Not supported:** audio; joint image-plus-text input (each input is embedded on its own; you can average vectors afterwards); documents and OCR-heavy content ("out of scope for this release").
- **Benchmarks are Mistral's own**, and the model is one day old. Nobody has tested it independently yet.

What is **unconfirmed**:

- **Hosted API.** The model card has no API name, endpoint, price or rate limit. The changelog's last entry is 30 Oct 2026. The [embeddings endpoint](https://docs.mistral.ai/api/endpoint/embeddings) already accepts `ImageURLChunk` and `AudioChunk` inputs, but it has no video chunk and lists no model that takes images or audio.
- **Apple GPU (MPS).** The model is tested on CPU (float32) and NVIDIA GPUs (bfloat16). On macOS the CPU-only torch build is installed. Whether MPS works, and how fast a clip runs on the M5, has to be measured.
- **Python 3.12.** The package is tested on Python 3.13, and our project pins 3.12.
- **Frame choice.** The example picks 16 evenly spaced frames with OpenCV. How the 16 frames were picked in training is not stated.
- **The Hugging Face repo name.** The paper page says `mistral-multimodal-embed-1B` and Hugging Face says `Mistral-Multimodal-Embed`.

**Other Mistral models.** In the pages read, no Mistral chat model is documented to take video. Several take images (for example Mistral Small 4, Mistral Large 4 and Ministral 3), and Voxtral takes audio. None of them make embeddings.

## 2. Using it: local run and API

**Local** (the main route). Load it with `transformers` `AutoModel`, `AutoTokenizer` and `AutoImageProcessor`, all with `trust_remote_code=True`. Then call `get_text_features`, `get_image_features` and `get_video_features`. Videos go in as `(T, 3, H, W)` tensors; the example uses T = 16.

`trust_remote_code` runs Python code from the repo. Read that code before the first run and pin a commit hash. The full-precision weights are about 5 GB in float32 (1.24 B × 4 bytes; the size is our estimate, not listed).

**API** (text only, as documented):

| Item | Value | Source |
|---|---|---|
| Endpoint | `POST https://api.mistral.ai/v1/embeddings` (EU: `api.eu.mistral.ai`) | [API ref](https://docs.mistral.ai/api/endpoint/embeddings), [regional](https://docs.mistral.ai/inference/regional-inference) |
| Body | `model`, `input` (string, list, `ImageURLChunk`, `AudioChunk`), `output_dimension`, `output_dtype` (float, int8, uint8, binary, ubinary), `encoding_format` | API ref |
| SDK | `mistralai`: `Mistral(api_key=...).embeddings.create(model=..., inputs=[...])` | [text embeddings](https://docs.mistral.ai/inference/embeddings/text-embeddings) |
| Limits | Batch size, maximum input and rate limits are not stated. The guide's example sends batches of 50. | same |
| Price | `mistral-embed` $0.10 per million input tokens; EU endpoint costs 1.1× list price; no price for Clipstral | [card](https://docs.mistral.ai/models/model-cards/mistral-embed-23-12), [regional](https://docs.mistral.ai/inference/regional-inference) |

## 3. What else it could do for the analyser later

| Use | How it would work | Fit with our rules |
|---|---|---|
| Text-to-shot search across past runs ("a dog on a beach") | Embed each shot's frames or 16-frame clip once and keep it in the run folder. Embed the query and rank shots by dot product. | Good. The search is code; the result is a ranked list with scores. |
| Near-duplicate frames (FR-8) | Same job SigLIP 2 does now; Clipstral scores higher on image retrieval (80.2 vs 73.1 for SigLIP2-So400m) | Possible swap, but only if a comparison shows it helps |
| Zero-shot shot labels (indoor/outdoor, location type, object present) | Cosine with a fixed list of text labels; code keeps the top label and its score | A measurement like the PANNs labels, but uncalibrated: it needs a threshold tested on labelled data |
| Clustering shots into scenes, finding repeated shots | Cosine between shots, then a fixed threshold | Good. Cheap and done in code. |
| Matching against a reference library ("closest look") | The supervisor's workflow: store reference vectors and return the nearest ones | Works for content. Camera movement and colour are tested in §5. |
| Checking Claude's description against the frames | Cosine between the description and the frames | **Not allowed:** a model would be scoring another AI's output |

**What an embedding cannot do.** It cannot say *why* two clips are close. A vector has no named parts. "The camera movement isn't quite there" has to come from something measured: optical flow for movement, colour statistics from ffmpeg `signalstats` for the look. If those measurements are needed to explain a match, they may be the simpler tool for camera movement and colour in the first place. The proof of concept checks this directly.

## 4. Data terms (for `docs/licences.md`)

These apply only when data goes to Mistral's API. The local Clipstral run sends nothing.

| Topic | What the sources say | Source |
|---|---|---|
| Model licence | Clipstral weights and code: Apache 2.0 | [Hugging Face](https://huggingface.co/mistralai/Mistral-Multimodal-Embed) |
| Ownership | "Customer (i) retains all ownership rights in Customer Data and (ii) owns all Output" (§3.1) | [Commercial Terms, 25 Sep 2026](https://legal.mistral.ai/terms/commercial-terms-of-service) |
| Training on inputs | No training on customer data or outputs, except under the opt-in/opt-out settings, feedback, an order form, or Labs/Preview models (§4.2). API opt-out: Admin panel › Privacy toggle. The Vibe and API toggles are separate. | Terms; [help article](https://help.mistral.ai/en/articles/455207-can-i-opt-out-of-my-input-or-output-data-being-used-for-training) |
| Default by plan | Reported: Scale plan opted out by default; Experiment (free) plan must switch the toggle off. **Unconfirmed** on a page I could read; check the toggle in the console. | secondary sources |
| Retention | No fixed period on the pages read. A help-centre article (now 404) reportedly said API logs are kept 30 days for auditing and not used for training: **unconfirmed**. The DPA lists API abuse monitoring as a use, excluded under ZDR (§2.3). | [DPA](https://legal.mistral.ai/terms/data-processing-addendum) |
| Zero data retention | On request, pay-as-you-go only, stateless endpoints including `/v1/embeddings`; not for Labs or Public Preview models; Mistral may approve or deny it | [ZDR](https://docs.mistral.ai/admin/monitor-comply/zero-data-retention), [privacy controls](https://docs.mistral.ai/admin/monitor-comply/privacy-data-controls) |
| Region | The global endpoint has "no specific inference location". `api.eu.mistral.ai` processes inference in the EU at 1.1× price; the control plane and storage are not regional. The DPA allows transfers under SCCs (§8). Sub-processors are listed at [trust.mistral.ai/subprocessors](https://trust.mistral.ai/subprocessors). | [regional](https://docs.mistral.ai/inference/regional-inference), DPA |

## 5. Proof of concept: does it add value for the analyser?

**The question.** On clips whose property is known from code, does Clipstral find the reference with
the same property better than what we already run (SigLIP 2), and does its video encoder see
movement that a per-frame average cannot?

**Inputs.** All ground truth is set by construction or by a labelled dataset. Nobody labels by hand.

| Set | How it is made | Classes | Clips | Chance P@1 |
|---|---|---|---|---|
| **Content** | 10 action classes × 5 clips from a labelled public dataset (UCF101; check its licence first). Clips are trimmed to ≤ 10 s. | 10 | 50 | 0.10 |
| **Camera movement** | 10 public-domain photos. ffmpeg `zoompan`/`crop` makes 5 moves from each: static, pan left, pan right, zoom in, zoom out. 4 s each. | 5 | 50 | 0.20 |
| **Colour look** | The same 10 photos, as static 4 s clips. ffmpeg filters make 6 looks: neutral, black and white, sepia, warm, cool, high contrast. | 6 | 60 | 0.17 |

On the two synthetic sets, each query is compared only with references made from **other** photos
(leave one photo out). A match must come from the property, not the picture. Zoom in and zoom out
are the same frames in reverse order, so an average over frames cannot tell them apart.

**Methods** (four per clip, all local):

1. **C-video:** Clipstral `get_video_features` on 16 evenly spaced frames.
2. **C-mean:** the average of Clipstral's image vectors for the same 16 frames.
3. **S-mean:** the average of SigLIP 2 image vectors (`google/siglip2-base-patch16-224`, already in the stack).
4. **Measured baseline:** a plain feature, no AI. For colour: a 3×16-bin HSV histogram from ffmpeg/numpy. For movement: the mean optical-flow vector over time (OpenCV Farnebäck, which is what "dropped" meant in the Requirements).

Optional text arm: Clipstral text vectors for prompts such as "a camera slowly zooming in", used as
zero-shot labels. Text from the API is not needed for this experiment.

**Vector store.** numpy (BSD-3): one `.npy` matrix per method and one JSON file of labels in
`runs/<id>/`. With about 160 vectors, a brute-force dot product takes well under a millisecond.
FAISS (MIT) or sqlite-vec (MIT/Apache-2.0) are only needed for a library of more than about 100k
vectors, so neither is installed now.

**Measured in code** (per set × method):

- P@1 and recall@3: is a clip of the same class at rank 1, or in the top 3?
- Separation: ROC AUC of cosine, same-class pairs vs different-class pairs, and the gap between their mean cosines.
- Order test: zoom-in vs zoom-out pairs from the same photo. How often each method tells them apart (cosine to the right class reference is higher).
- Cost ($, expected 0), seconds per clip, peak memory, on the M5 (CPU; MPS if it works).

**Expectation and pass marks, committed before the run** (proposals; the owner sets the final numbers):

| Claim | Passes if | Fails if |
|---|---|---|
| Clipstral is better for content | C-video P@1 ≥ 0.80 **and** ≥ S-mean + 0.05 | Below S-mean + 0.05 |
| The video encoder sees movement | Camera P@1 (C-video) ≥ 0.60 and the order test ≥ 0.80 | Order test ≤ 0.60 (it ignores order) |
| Embeddings beat measurement for looks | C-video colour P@1 ≥ histogram P@1 | Histogram is equal or better |
| It is fast enough | ≤ 3 s per 16-frame clip on the M5 | > 10 s per clip |

What I expect: content passes, colour loses to the histogram, and camera movement is weak but above chance.

**Decision rule.** If only content passes, Clipstral is worth a later "search past runs" feature and
nothing more. If camera movement and colour pass, the supervisor's reference-matching idea has
support. If S-mean equals C-video everywhere, SigLIP 2 already covers it and Clipstral adds nothing.

**Tests.** Tests use a tiny fake embedder (fixed vectors) and check the scoring code: P@k, AUC and
leave-one-out. They never load Clipstral and never call an API. The real run is the owner's press.

**Estimated cost.** $0 API. Time: about 160 clips × 4 methods on CPU. The per-clip speed is unknown
until task E2 measures it; the budget is 30 minutes for the whole run. One-off downloads: about 5 GB
of weights, and the UCF101 subset.

**Where it fits.** A side comparison after Part 2's report is approved and before Part 3. By then
the run folder, SigLIP 2 and the scoring habits all exist. It has four tasks, each ending with a stop:

| Task | Builds | Stop and show |
|---|---|---|
| E1 | Licence check in `docs/licences.md` (Clipstral, OpenCV, UCF101, photos); synthetic clip generator (ffmpeg); content subset | The 160 clips and their label file |
| E2 | Embedders for the four methods; vectors saved per run; time and memory logged | Vector files and the speed on the M5 |
| E3 | Scoring (P@k, AUC, order test) with tests on fake vectors; expectation committed | Tests passing; the committed expectation |
| E4 | The comparison run and a report of 2 pages or fewer in `docs/reports/` | The table of results against the pass marks |

## 6. Alternatives

| Model | Licence | Video | Runs on the Mac | Video retrieval* | Note |
|---|---|---|---|---|---|
| SigLIP 2 (base, in the stack) | Apache 2.0 | No; average of frames | Yes (in plan) | 46.7 (So400m) | Already installed in Part 2; frame order is lost |
| **Clipstral** | Apache 2.0 | Yes, 16 frames, order-aware | CPU confirmed; MPS unconfirmed | 64.0 | One day old; Mistral's own numbers |
| Qwen3-VL-Embedding-2B | Apache 2.0 (to check) | Yes | Unconfirmed | 61.9 | Slightly better on video classification (57.8 vs 57.0) |
| PE-Core-L (Meta) | Apache 2.0 (to check) | Average of frames | Likely | 55.4 | Smaller (0.67 B) |
| `mistral-embed` on Claude's shot text | API, paid | Through text only | No (API) | n/a | Under $0.001 per video; searches what Claude wrote, not the pixels |

\* Mean R@1 over 5 video retrieval benchmarks, as reported on the
[Clipstral Hugging Face page](https://huggingface.co/mistralai/Mistral-Multimodal-Embed). These are
Mistral's own numbers, not checked independently.

**Risks.**

- The model is brand new: no independent results, and the code is loaded with `trust_remote_code`.
- Mac speed is unknown.
- Python 3.12 is untested.
- 16 frames can miss a short shot. A 60 s clip gives about one frame every 4 s, the same weakness Part 1 measures at 1 fps. Embedding per shot avoids it.
- Camera movement and colour are out of scope in the Requirements ("not how it was filmed").

## 7. Open decisions for the owner

1. **Scope.** Should camera movement and colour look come back as probe sets, even though the Requirements and CLAUDE.md say the analyser describes content, not filming? Or should the PoC test content only?
2. **Placement.** A 4-task side comparison after Part 2's report (proposed), or later as its own part.
3. **Pass marks.** Confirm or change the numbers in §5 before E3 commits them.
4. **Content dataset.** UCF101 subset (licence to check) or another labelled set.
5. **API at all?** Clipstral has no published API ID, so the PoC is local only. The one API use would be `mistral-embed` on shot text. Decide if that arm is wanted, and if so: EU endpoint, ZDR request, training toggle off.
6. **The "why" layer.** If matches need an explanation, accept that it comes from measured features (optical flow, colour statistics), not from the embedding, and not from Claude judging the match.
