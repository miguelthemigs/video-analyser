# Real videos that come with answers

Research note, 2 December 2026. Nothing was downloaded or installed. Every fact links to the page it
came from. Anything those pages do not say is marked **unconfirmed**. Rule used: the labels must be
made by people (the dataset's publishers), never by an AI model.

## Answer first

1. **No single free dataset checks everything.** Cuts, speech, sounds and on-screen text come from
   different datasets.
2. **Best small test (10-20 clips), no registration:**
   - **Cuts:** BBC Planet Earth (Zenodo, CC BY 4.0). Optional second set: SHOT (short-form videos, but no data licence is stated).
   - **Speech + who speaks:** EasyCom (CC BY-NC 4.0). The words are human transcripts with start and end frames per utterance.
   - **Sounds:** Perception Test (CC BY 4.0, videos included, 215 MB sample zip).
3. **Word-level times on real video:** none of the freely downloadable sets has them except AMI,
   which we already use. LRS3 had them, but it is no longer distributed.
4. **On-screen text:** every video-text set found needs registration or a signed agreement.
5. **Per-shot descriptions:** no set fits the rule. Shot2Story's cuts come from TransNetV2 and its
   captions began as MiniGPT-4 drafts, so both are AI output.

## 1. Shot cuts

| Dataset | Labels and precision | Licence | How to get it | Size | Fit for ≤ 60 s |
|---|---|---|---|---|---|
| **BBC Planet Earth** | Start and end frame of every shot. About 4,900 shots and 670 scenes ([AImageLab](https://aimagelab-legacy.ing.unimore.it/imagelab/page.asp?IdPage=12), [readme](https://zenodo.org/records/14865504/files/readme.txt)) | Zenodo record: **CC BY 4.0** ([record](https://zenodo.org/records/14865504)). The footage is BBC's, and the record has no copyright note, so the footage's own rights are **unclear** | Direct download from Zenodo: 11 MP4s and annotations. No registration | 4.8 GB, 11 episodes of about 50 min | Good. Cut any 60 s window and keep the cuts inside it |
| **SHOT (AutoShot)** | Start and end frame per shot, made by humans frame by frame. The 200 test videos were checked twice (2,716 shots). 30% of transitions are gradual ([paper](https://ar5iv.labs.arxiv.org/html/2304.06116)) | Repo is **MIT** (code). **No data licence is stated.** The videos come from a short-video platform (authors are at Kuaishou). Faces are blurred ([repo](https://github.com/wentaozhu/AutoShot)) | Google Drive or Baidu, no registration. Labels on GitHub | 853 videos, about 25 GB of zips | Very good. Average length is 39.5 s and the videos are short-form, like ours |
| **ClipShots** | Cuts and gradual transitions; the format is not described on the page ([repo](https://github.com/Tangshitao/ClipShots)) | Repo is **MIT**. The videos come from YouTube and Weibo; their rights are **unclear** | Baidu or Google Drive, no registration | 1-20 min per video; the count is not given | Medium: needs trimming |
| **RAI** | 10 Rai Scuola broadcasts with 722 cuts and 263 gradual transitions, labelled by experts ([TransNet paper](https://ar5iv.labs.arxiv.org/html/1906.03363)) | **Unconfirmed.** The official page was not found; only a third-party [Figshare](https://figshare.com/articles/dataset/Video_Data_sets/27993446) copy turned up | Unconfirmed | 10 videos | Medium |
| **TRECVID SBD 2003-2007** | Reference transitions | LDC **non-commercial** agreement ([NIST](https://www-nlpir.nist.gov/projects/trecvid/past.data.table.html)) | Signed form, then a DVD | News video | Poor: paperwork |

## 2. Speech, speaker and speech ranges

| Dataset | Labels and precision | Licence | How to get it | Size | Fit |
|---|---|---|---|---|---|
| **EasyCom** | Human transcripts per utterance, with start and end **frame** (20 fps), the speaker and the target of speech. Faces have participant IDs ([repo](https://github.com/facebookresearch/EasyComDataset)) | **CC BY-NC 4.0**, non-commercial | GitHub release, no registration: 33 parts, about 71 GB in total. **Unconfirmed** whether one part can be unpacked on its own | 5.3 h of usable data | Very good: it is already cut into 1-min segments. One continuous shot from smart glasses in a noisy restaurant |
| **AVA-Speech / AVA-ActiveSpeaker** | Speech ranges in seconds, labelled clean speech, speech with music or speech with noise. Which visible face is speaking, per frame ([AVA](https://sites.research.google/gr/ava/download/)) | Labels: **CC BY 4.0**. The films' own rights are **unclear** | Videos sit on CVDF's S3, direct download with no registration ([CVDF](https://github.com/cvdfoundation/ava-dataset)) | 160 films, 15 min labelled each | Good: trim 60 s windows. Real film cuts (not labelled). **No words** |
| AMI (already used) | Word times, speaker per camera | CC BY 4.0 | Direct | - | In use |
| LRS3-TED | Word-level alignments | Was CC BY 4.0 / TED CC BY-NC-ND | The official page now returns 404. A [mirror](https://huggingface.co/datasets/TheNHz/ellipsis-lrs3-raw) reports it was withdrawn (unofficial source) | - | Not available |
| How2 | Transcripts | Repo CC BY-SA 4.0. Videos under the YouTube licence | Request form; "most" videos are removed from YouTube ([repo](https://github.com/srvk/how2-dataset)) | - | Poor |
| VoxConverse | Who speaks when (semi-automatic, so partly AI) | Not stated | Audio "not available" ([page](https://www.robots.ox.ac.uk/~vgg/data/voxconverse/)) | - | Poor |

## 3. Sound events and music

| Dataset | Labels and precision | Licence | How to get it | Size | Fit |
|---|---|---|---|---|---|
| **Perception Test** | Human sound segments (16 labels) with start and end **frame** and µs times. Also action segments and object boxes. Real phone videos made by consenting participants ([repo](https://github.com/google-deepmind/perception_test), [paper](https://arxiv.org/html/2305.13786)) | **CC BY 4.0** for videos and labels, Apache 2.0 for code | Direct Google Storage links, no registration | 11.6k videos. The **sample zip is 215 MB** | Very good: average 23 s. Mostly one take. Participants were told not to record their voices, so there is little speech |
| AudioSet strong | Sound events, start and end to the millisecond ([page](https://research.google.com/audioset/download_strong.html)) | Labels CC BY 4.0 | YouTube IDs only, and some videos are dead | 120k clips of 10 s | Good length, but videos must be fetched from YouTube |
| EPIC-SOUNDS | 44 classes, start and end to the millisecond, plus 24 kHz sample index ([repo](https://github.com/epic-kitchens/epic-sounds-annotations)) | EPIC-KITCHENS: **CC BY-NC 4.0** ([licence](https://github.com/epic-kitchens/epic-kitchens-100-annotations)) | Download script, no registration | 700 long kitchen videos | Medium: trim |
| VGGSound | One label per 10 s clip, **no times** | CC BY 4.0; copyright stays with owners ([page](https://www.robots.ox.ac.uk/~vgg/data/vggsound/)) | Downloads withdrawn; YouTube IDs only | 200k clips | Poor |

## 4. On-screen text

| Dataset | Labels | Licence | How to get it | Fit |
|---|---|---|---|---|
| ICDAR 2015 Text in Videos | Word boxes on every frame; 10 s to 1 min clips ([RRC](https://rrc.cvc.uab.es/?ch=3)) | Not shown | **Registration** (free, "expression of interest") | Good length |
| BOVText | Per-frame words, with caption and scene text tagged separately ([repo](https://github.com/weijiawu/BOVText-Benchmark)) | **Non-commercial**, signed agreement | Supervisor signs, then email | Good, but slow to obtain |
| RoadText-1K | Per-frame boxes and transcriptions, 1,000 driving clips ([CVIT](https://cvit.iiit.ac.in/research/projects/cvit-projects/roadtext-1k)) | Non-commercial according to a third-party [mirror](https://fmi-data-index.github.io/roadtext_1k.html); **unconfirmed** | Unconfirmed | Scene text, not burned-in text |

## 5. Descriptions and shot type

| Dataset | Labels | Licence | Problem |
|---|---|---|---|
| Shot2Story | Per-shot captions, 16 s videos with about 4 shots | CC BY-NC-SA 4.0 ([repo](https://github.com/bytedance/Shot2Story)) | Cuts by TransNetV2. Captions began as MiniGPT-4 drafts. ASR by Whisper ([paper](https://arxiv.org/html/2312.10300)). **Breaks the no-AI rule** |
| MovieShots | Shot scale (close-up to long) and movement, labelled by film professionals ([project](https://movienet.github.io/projects/eccv20shot.html)) | **Unconfirmed** | Trailer URLs only |
| VATEX | 10 captions per 10 s clip | CC BY 4.0 ([page](https://eric-xw.github.io/vatex-website/download.html)) | YouTube IDs only. One caption per clip, not per shot |
| ActivityNet Captions | Sentences with start and end times, about 2.5 min videos ([page](https://cs.stanford.edu/people/ranjaykrishna/densevid/)) | Not stated | YouTube |
| Charades / MSR-VTT | Clip descriptions | Charades non-commercial ([AI2](https://allenai.org/data/charades)); MSR-VTT unclear | Free text, not per shot |

Captions are free text, so code cannot score them with a yes/no rule. At best they allow keyword
checks. Perception Test action segments and MovieShots scale labels are the scorable kind.

## Recommendation

| # | Dataset | Checks | Why | Watch out |
|---|---|---|---|---|
| 1 | **BBC Planet Earth** (Zenodo) | Cuts, frame-exact | Clearest stated licence of any cut set, direct download, human labels | Rights to the BBC footage are unclear: research use only, do not redistribute. Check that frame numbers match the Zenodo MP4s (count frames in code) |
| 2 | **EasyCom** | Spoken words, utterance start (frame), who speaks | Human transcripts, clean licence, already 1-min segments, no registration | Non-commercial. About 71 GB download. Times are per utterance, not per word. One shot only |
| 3 | **Perception Test** | Sound event ranges; also "no cut" clips and action segments | CC BY 4.0 including videos, 215 MB sample, 23 s clips | Little speech, no music labels, no cuts |
| 4 (optional) | **SHOT** | Cuts on short-form video | Closest to our videos (39.5 s), human labels checked twice | No data licence stated; blurred faces. Use only if the owner accepts that |

For music ranges and "who is speaking" in edited film, add **AVA-Speech/ActiveSpeaker** (CC BY 4.0
labels, direct S3 download). Before any download, each chosen set needs its row in
`docs/licences-sources.md`.

**Unconfirmed:** the RAI official source; the ClipShots label format; whether one EasyCom part
unpacks alone; whether the Google Drive links still work without sign-in (the SHOT folder listed
its files when fetched); the licences of ICDAR, RoadText and MovieShots.
