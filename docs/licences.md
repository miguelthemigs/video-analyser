# Licences

Every part is checked here before it is installed (NFR-5). Checked on 2 Dec 2026 from the package
metadata and the model cards; "to verify" marks what was not read at the source.

## Code and models

| Part | Version | Code licence | Weights licence | Source |
|---|---|---|---|---|
| ffmpeg / ffprobe (conda-forge build) | 9.1 | GPL v3 (this build, `ffmpeg -L`) | – | https://ffmpeg.org/legal.html |
| parakeet-mlx | 0.8.0 | Apache-2.0 | – | https://github.com/senstella/parakeet-mlx |
| Parakeet TDT 0.6B v3 (`mlx-community/parakeet-tdt-0.6b-v3`) | v3 | – | CC BY 4.0 (NVIDIA model card) | https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3 |
| panns-inference | 0.1.1 | MIT | – | https://github.com/qiuqiangkong/panns_inference |
| PANNs `Cnn14_DecisionLevelMax` checkpoint | mAP 0.385 | – | CC BY 4.0 (Zenodo record 3987831, to verify) | https://zenodo.org/record/3987831 |
| transnetv2-pytorch (TransNetV2, weights in the package) | 1.0.5 | MIT | MIT (TransNetV2, Souček & Lokoč) | https://github.com/allenday/transnetv2_pytorch |
| Mistral Multimodal Embed 1B (`mistralai/Mistral-Multimodal-Embed-1B`, revision bfdaf7bd; embedding PoC only, lab) | 1B | Apache-2.0 (remote code read: no network/shell calls) | Apache-2.0 | https://huggingface.co/mistralai/Mistral-Multimodal-Embed-1B |
| opencv-python-headless (PoC baseline only) | 5.1 | Apache-2.0 | – | https://github.com/opencv/opencv-python |
| librosa | 1.0.1 | ISC | – | https://librosa.org |
| SigLIP 2 (`google/siglip2-base-patch16-224`) | – | – | Apache-2.0 (model card) | https://huggingface.co/google/siglip2-base-patch16-224 |
| transformers | 5.25.0 | Apache-2.0 | – | https://github.com/huggingface/transformers |
| torch | 2.15.0 | BSD-style (Apache-2.0 in metadata) | – | https://pytorch.org |
| mlx | 0.32.5 | MIT | – | https://github.com/ml-explore/mlx |
| LangGraph | 1.2.25 | MIT | – | https://github.com/langchain-ai/langgraph |
| anthropic (Python SDK) | 2.16.0 | Apache-2.0 | – | https://github.com/anthropics/anthropic-sdk-python |
| pydantic, numpy, soundfile, pillow, python-dotenv | – | MIT / BSD / MIT-CMU / BSD | – | package metadata |
| FastAPI / Starlette (backend for the screens) | 0.165.0 / 1.10.0 | MIT / BSD-3-Clause | – | https://github.com/fastapi/fastapi |
| uvicorn / python-multipart | 0.55.0 / 0.0.34 | BSD-3-Clause / Apache-2.0 | – | package metadata |
| React / react-dom (screens) | 18.3.1 | MIT | – | https://github.com/facebook/react |
| Vite, @vitejs/plugin-react, TypeScript (build only) | 6.3.5 / 4.5.2 / 5.8.3 | MIT / MIT / Apache-2.0 | – | package metadata |
| Fonts: Bodoni Moda, Jost, Michroma, Martian Mono (Google Fonts) | – | SIL Open Font License 1.1 | – | https://fonts.google.com |

## Outside services

| Service | Used for | What is sent | Data terms (to verify against the current commercial terms) |
|---|---|---|---|
| Anthropic API (Claude Opus 5.5, Sonnet 5.5) | shot descriptions, summary | chosen, resized frames and text only | API inputs are not used for training by default under Anthropic's commercial terms; retention per the current terms |

## Source footage

See `docs/licences-sources.md` (AMI CC BY 4.0, Wikimedia Commons CC BY-SA 4.0, Big Buck Bunny CC BY 3.0).
