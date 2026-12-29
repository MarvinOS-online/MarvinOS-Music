# Licensing survey

Checked 2026-12-28 against model cards and license files. This is a
working note for MarvinOS, not legal advice.

## MarvinOS rules that apply

1. MarvinOS-authored software is AGPLv3. Commercial use without a support
   contract is allowed.
2. AIFS ships only commercially permissible weights: Apache 2.0 or
   equivalent. Qwen Research / non-commercial checkpoints were removed
   from the product model list.
3. Third-party models keep their own licenses. Code and weights can differ
   (MusicGen is the usual trap: MIT code, CC-BY-NC weights).
4. A future ship list should stay on MIT / Apache-2.0 weights so commercial
   use does not depend on a revenue cap or a research-only grant.

## Music models

| Model | Weights license | Commercial under MarvinOS rule? | Notes |
|---|---|---|---|
| [ACE-Step 1.5](https://huggingface.co/ACE-Music/Ace-Step1.5) | MIT | Yes | Lyrics-to-song via `caption` + `lyrics`. Follow-up modes: cover, repaint/continue, and base-only extract/lego/complete. LM planners are fine-tuned from Apache-2.0 Qwen3. Core download about 10 GB. |
| [ACE-Step v1 3.5B](https://huggingface.co/ACE-Music/ACE-Step-v1-3.5B) | Apache-2.0 | Yes | Card license is Apache 2.0. Older than 1.5; authors report RTX 3090 generation faster than real time. |
| [YuE v1](https://huggingface.co/m-a-p/YuE-s1-7B-anneal-en-cot) | Apache-2.0 | Yes | Authors relicensed v1 to Apache-2.0 on 2025-01-30 and encourage credit. |
| [YuE2-3B](https://huggingface.co/m-a-p/YuE2-3B) | CC-BY-NC-4.0 | No | Individual creators may monetize outputs; companies need a separate license. Weights stay non-commercial. |
| [HeartMuLa-oss-3B](https://huggingface.co/HeartMuLa/HeartMuLa-oss-3B) | Apache-2.0 | Yes | Codec and transcriber checkpoints must be checked separately. MuLaCover official weights are CC-BY-NC. |
| [Stable Audio Open 1.0](https://huggingface.co/stabilityai/stable-audio-open-1.0) | Stability AI Community License | No for a ship list | Commercial use is tied to Stability's community terms, including a revenue cap and registration. Better at sound effects than music. No realistic vocals. |
| Stable Audio 3 Small / Medium | Stability AI Community License | No for a ship list | Same revenue-cap family as Stable Audio Open. Medium also carries Gemma terms on its text encoder. |
| [MusicGen](https://huggingface.co/facebook/musicgen-small) (small/medium/large/melody) | CC-BY-NC-4.0 | No | Code is MIT. Weights are non-commercial. MAGNeT, AudioGen, and JASCO use the same split. |
| DiffRhythm | mixed / community terms | Recheck before any use | Do not treat it as Apache/MIT without reading the current weight license. |

## Recommendation

Start with **ACE-Step 1.5**. It is MIT, fits consumer VRAM, takes lyrics,
and already has follow-up edit modes. Keep YuE v1 and HeartMuLa as second
lyrics-to-song options. Leave MusicGen, YuE2, and Stability Audio weights
out of any MarvinOS product path.

Community fine-tunes do not inherit the base license. Recheck every LoRA.

## Classical / non-model tools already in Debian

These are useful for composition, MIDI, and rendering even without a
generative model. They are not installed on this host yet, except FFmpeg:

- FFmpeg (installed)
- FluidSynth, Timidity, Hydrogen, LMMS, Ardour, MuseScore, LilyPond, SoX
  (available from Debian)

Debian packages keep their own licenses (often GPL). They can sit beside
AGPL MarvinOS code as separate programs.

## Sources checked

- ACE-Step 1.5 Hugging Face card, GitHub MIT LICENSE, Tutorial, and API docs
- ACE-Step v1 3.5B Hugging Face card (Apache-2.0)
- YuE v1 Hugging Face card (Apache-2.0 announcement)
- YuE2 Hugging Face LICENSE (CC-BY-NC-4.0 plus individual-creator addendum)
- HeartMuLa Hugging Face card and heartlib Apache-2.0 notice
- MusicGen small Hugging Face card (CC-BY-NC-4.0 weights)
- Stable Audio Open 1.0 Hugging Face card (Stability AI Community License)
- AIFS `native/env/ollama-models.txt` commercial-weight rule
