#!/usr/bin/env python3
"""Native cross-platform (Windows/macOS/Linux) helper pipeline for meanwhile-mayank-style-reels.

Replaces the zsh-only scripts (check_setup.sh, new_reel.sh, transcribe.sh, music_bed.sh,
loudnorm.sh, contact_sheet.sh) so the entire reel workflow runs cleanly in native Windows
PowerShell/Python without WSL2, zsh, or bc.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent


def run(cmd, capture=False):
    return subprocess.run(cmd, check=True, text=True, capture_output=capture, encoding="utf-8", errors="replace")


def ffprobe_duration(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        text=True,
    ).strip()
    return float(out)


def cmd_check(_args):
    checks = []
    for name in ("ffmpeg", "ffprobe", "node", "npx"):
        p = shutil.which(name)
        checks.append((name, "OK" if p else "MISSING", p or "not on PATH"))
    for mod in ("PIL", "numpy", "scipy", "torch", "torchvision", "transformers", "timm", "einops", "kornia", "soundfile"):
        try:
            __import__(mod)
            extra = ""
            if mod == "torch":
                import torch
                extra = f"CUDA={torch.cuda.is_available()}"
            checks.append((f"python:{mod}", "OK", extra))
        except Exception:
            checks.append((f"python:{mod}", "MISSING", "pip install needed" if mod in ("PIL", "numpy") else "optional"))
    biref_cache = os.environ.get("MM_BIREFNET_CACHE", "").strip() or (r"H:\mm_models\hf_cache" if os.path.exists("H:\\") else "")
    biref_hit = False
    if biref_cache and (Path(biref_cache) / "models--ZhengPeng7--BiRefNet-V2-DIS5K").exists():
        biref_hit = True
    checks.append(("birefnet-v2-dis5k", "OK" if biref_hit else "ON_DEMAND", biref_cache or "default HF cache"))
    for name, val in [("rembg", shutil.which("rembg")), ("whisper-cli", shutil.which("whisper-cli"))]:
        checks.append((name, "OK" if val else "OPTIONAL", val or "BiRefNet-V2 / color cutout / CUDA transformers ready"))
    print("MM-Reels Cross-Platform Setup Check")
    print("-" * 56)
    for k, st, detail in checks:
        print(f"{k:<24} {st:<10} {detail}")


def master_voiceover(
    src_path: str,
    out_mp3: str,
    target_lufs: float = -12.0,
    target_tp: float = -1.5,
    trim_silence: bool = True,
):
    """Master raw speech for mobile/outdoor Shorts clarity: trim dead lead-in, EQ, compression, and -12 LUFS loudnorm."""
    out_p = Path(out_mp3).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav = out_p.with_name(out_p.stem + "_pre.tmp.wav")
    trim_prefix = (
        "silenceremove=start_periods=1:start_duration=0.04:start_threshold=-42dB:start_silence=0.05,"
        "areverse,"
        "silenceremove=start_periods=1:start_duration=0.10:start_threshold=-42dB:start_silence=0.08,"
        "areverse,"
        if trim_silence
        else ""
    )
    pre_af = (
        f"aformat=sample_fmts=fltp:sample_rates=48000,{trim_prefix}"
        "highpass=f=85,"
        "equalizer=f=2800:width_type=o:width=1.4:g=2.5,"
        "equalizer=f=5500:width_type=o:width=1.5:g=1.5,"
        "acompressor=threshold=-21dB:ratio=3:attack=8:release=120:makeup=2.5dB,"
        "alimiter=limit=0.92"
    )
    run(["ffmpeg", "-v", "error", "-y", "-i", src_path, "-af", pre_af, "-c:a", "pcm_s16le", str(tmp_wav)])
    try:
        p = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", str(tmp_wav), "-af",
             f"loudnorm=I={target_lufs}:TP={target_tp}:LRA=5:print_format=json", "-f", "null", "-"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        m = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", p.stderr)
        if m:
            j = json.loads(m.group(0))
            ln_af = (
                f"loudnorm=I={target_lufs}:TP={target_tp}:LRA=5:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
                f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=48000"
            )
        else:
            ln_af = f"loudnorm=I={target_lufs}:TP={target_tp}:LRA=5,aresample=48000"
        run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp_wav), "-af", ln_af, "-b:a", "192k", str(out_p)])
    finally:
        if tmp_wav.exists():
            tmp_wav.unlink()


def cmd_vo_master(args):
    master_voiceover(
        args.in_audio,
        args.out_mp3,
        float(args.lufs),
        float(args.tp),
        trim_silence=not getattr(args, "no_trim", False),
    )
    ev = subprocess.run(["ffmpeg", "-hide_banner", "-i", args.out_mp3, "-af", "ebur128=peak=true", "-f", "null", "-"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    for ln in ev.splitlines()[-10:]:
        if "I:" in ln or "Peak:" in ln or "LRA:" in ln:
            print("vo-master", ln.strip())


def cmd_new(args):
    target = Path(args.target_dir).resolve()
    if (target / "index.html").exists():
        sys.exit(f"Refusing to overwrite existing composition: {target / 'index.html'}")
    (target / "assets" / "images_in").mkdir(parents=True, exist_ok=True)
    (target / "transcript").mkdir(parents=True, exist_ok=True)
    (target / "renders").mkdir(parents=True, exist_ok=True)

    shutil.copytree(SKILL_DIR / "templates" / "starter", target, dirs_exist_ok=True)
    for tpl, dst in [
        ("BEAT_SHEET_TEMPLATE.md", "BEAT_SHEET.md"),
        ("IMAGES_NEEDED_TEMPLATE.md", "IMAGES_NEEDED.md"),
        ("SCRIPT_TEMPLATE.md", "SCRIPT.md"),
        ("PROGRESS_TEMPLATE.md", "PROGRESS.md"),
    ]:
        shutil.copy2(SKILL_DIR / "templates" / tpl, target / dst)

    dur = float(args.duration) if args.duration else None
    if args.audio:
        vo_raw = target / "assets" / "audio" / "voiceover_raw.mp3"
        vo_out = target / "assets" / "audio" / "voiceover.mp3"
        vo_raw.parent.mkdir(parents=True, exist_ok=True)
        run(["ffmpeg", "-v", "error", "-y", "-i", args.audio, "-ar", "48000", "-b:a", "192k", str(vo_raw)])
        if getattr(args, "no_vo_master", False):
            shutil.copy2(vo_raw, vo_out)
        else:
            master_voiceover(str(vo_raw), str(vo_out), trim_silence=not getattr(args, "no_trim", False))
        if dur is None:
            dur = round(ffprobe_duration(str(vo_out)) + 0.03, 2)
    if dur is None:
        dur = 45.0

    idx = target / "index.html"
    html = idx.read_text(encoding="utf-8")
    html = re.sub(r'data-duration="[^"]+" data-width', f'data-duration="{dur:.2f}" data-width', html)
    html = re.sub(r'^const END = [^;]+;', f'const END = {dur:.2f};', html, flags=re.M)
    idx.write_text(html, encoding="utf-8")
    print(f"Created reel at {target} ({dur:.2f} s)")


def detect_speech_chunks(wav_path: str, dur: float, noise_db: float = -36.0, min_sil: float = 0.25):
    log = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", wav_path, "-af", f"silencedetect=noise={noise_db}dB:d={min_sil}", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    ).stderr
    st = [float(x) for x in re.findall(r"silence_start:\s*([\d.]+)", log)]
    en = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", log)]
    if len(en) < len(st):
        en.append(dur)
    chunks, cur = [], 0.0
    for s, e in zip(st, en):
        if s - cur > 0.15:
            chunks.append((cur, s))
        cur = e
    if dur - cur > 0.15:
        chunks.append((cur, dur))
    if not chunks:
        chunks = [(0.0, dur)]
    merged = []
    for a, b in chunks:
        if merged and (b - merged[-1][0]) <= 8.0 and (a - merged[-1][1]) < 0.45:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    final = []
    for a, b in merged:
        while b - a > 8.5:
            final.append((a, a + 8.0))
            a += 8.0
        final.append((a, b))
    return final


def distribute_words_in_span(text: str, start: float, end: float):
    toks = [w for w in re.split(r"\s+", text.strip()) if w]
    if not toks:
        return []
    weights = [max(1, len(re.sub(r"[^\w\u0900-\u097F]", "", t))) for t in toks]
    tot = sum(weights)
    span = max(0.05, end - start)
    out, cur = [], start
    for t, wt in zip(toks, weights):
        dt = span * (wt / tot)
        out.append({"word": t, "start": round(cur, 3), "end": round(cur + dt, 3)})
        cur += dt
    return out


def cmd_transcribe(args):
    import numpy as np
    import torch
    from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor, pipeline

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    dur = ffprobe_duration(args.audio)

    raw_bytes = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", args.audio, "-ar", "16000", "-ac", "1", "-f", "f32le", "-"]
    )
    samples = np.frombuffer(raw_bytes, dtype=np.float32)

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if torch.cuda.is_available() else torch.float32
    try:
        model = AutoModelForSpeechSeq2Seq.from_pretrained(args.model, dtype=dtype, local_files_only=True)
        processor = AutoProcessor.from_pretrained(args.model, local_files_only=True)
    except Exception:
        model = AutoModelForSpeechSeq2Seq.from_pretrained(args.model, dtype=dtype)
        processor = AutoProcessor.from_pretrained(args.model)

    model.to(device)
    asr = pipeline(
        "automatic-speech-recognition",
        model=model,
        tokenizer=processor.tokenizer,
        feature_extractor=processor.feature_extractor,
        dtype=dtype,
        device=device,
    )

    lang_map = {"mr": "marathi", "hi": "hindi", "en": "english"}
    gen_kwargs = {"task": "transcribe", "repetition_penalty": 1.2, "no_repeat_ngram_size": 4}
    if args.lang in lang_map:
        gen_kwargs["language"] = lang_map[args.lang]

    script_lines = []
    if args.script and os.path.exists(args.script):
        raw_script = Path(args.script).read_text(encoding="utf-8-sig")
        script_lines = [re.sub(r"\s+", " ", ln.strip()) for ln in raw_script.splitlines() if ln.strip() and not ln.strip().startswith("#")]
        if script_lines and hasattr(processor, "get_prompt_ids"):
            try:
                gen_kwargs["prompt_ids"] = processor.get_prompt_ids(" ".join(script_lines)[:220], return_tensors="pt").to(device)
            except Exception:
                pass

    def run_asr(inp_audio, **extra):
        try:
            return asr(inp_audio, generate_kwargs=gen_kwargs, **extra)
        except Exception:
            safe = {k: v for k, v in gen_kwargs.items() if k in ("task", "language")}
            return asr(inp_audio, generate_kwargs=safe, **extra)

    chunks = detect_speech_chunks(args.audio, dur)
    phrases, words = [], []
    for idx, (st, en) in enumerate(chunks):
        seg = samples[int(st * 16000):int(en * 16000)]
        if len(seg) < 1600:
            continue
        inp = {"raw": seg, "sampling_rate": 16000}
        try:
            out = run_asr(inp, return_timestamps="word")
            txt = out.get("text", "").strip()
            pobj = {"idx": idx, "start": round(st, 3), "end": round(en, 3), "text": txt}
            if script_lines and txt:
                best = max(script_lines, key=lambda ln: SequenceMatcher(None, txt, ln).ratio())
                if SequenceMatcher(None, txt, best).ratio() >= 0.32:
                    pobj["script_hint"] = best
            phrases.append(pobj)
            w_chunks = out.get("chunks", [])
            if w_chunks and all(c.get("timestamp") for c in w_chunks):
                for wc in w_chunks:
                    ts0, ts1 = wc["timestamp"]
                    w_st = st + (ts0 if ts0 is not None else 0.0)
                    w_en = st + (ts1 if ts1 is not None else (ts0 + 0.25 if ts0 is not None else (en - st)))
                    words.append({"word": wc["text"].strip(), "start": round(w_st, 3), "end": round(w_en, 3)})
            else:
                words.extend(distribute_words_in_span(txt, st, en))
        except Exception:
            out = run_asr(inp)
            txt = out.get("text", "").strip()
            phrases.append({"idx": idx, "start": round(st, 3), "end": round(en, 3), "text": txt})
            words.extend(distribute_words_in_span(txt, st, en))

    align_path = out_dir / "align.json"
    tsv_path = out_dir / "words.tsv"
    align_path.write_text(json.dumps({
        "backend": f"silence-bounded-whisper ({device})",
        "model": args.model,
        "language": args.lang,
        "duration": round(dur, 3),
        "phrases": phrases,
        "words": words,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    tsv_path.write_text("".join(f"{w['start']:.2f}\t{w['end']:.2f}\t{w['word']}\n" for w in words), encoding="utf-8")
    print(f"Aligned {len(phrases)} phrases / {len(words)} words -> {tsv_path}")


def cmd_music_bed(args):
    sw, end = float(args.switch_s), float(args.end_s)
    fade_st = max(0.0, sw - 1.0)
    dark_end = sw + 0.4
    calm_len = max(0.5, end - sw)
    out_st = max(0.0, end - 1.5)
    ms = int(round(sw * 1000))
    flt = (
        f"[0:a]aformat=channel_layouts=stereo,aresample=48000,atrim=0:{dark_end:.3f},asetpts=PTS-STARTPTS,"
        f"afade=t=out:st={fade_st:.3f}:d=1.4,volume={args.dark_vol}[a];"
        f"[1:a]aformat=channel_layouts=stereo,aresample=48000,atrim=start={args.calm_start}:duration={calm_len:.3f},"
        f"asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.12,lowpass=f=5500,volume={args.calm_vol},adelay={ms}|{ms},apad=whole_dur={end:.3f}[b0];"
        f"[2:a]aformat=channel_layouts=stereo,aresample=48000,apad=whole_dur={end:.3f}[key];"
        f"[b0][key]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=300:makeup=1[b1];"
        f"[b1]afade=t=out:st={out_st:.3f}:d=1.5[b];"
        f"[a][b]amix=inputs=2:normalize=0:duration=longest,atrim=0:{end:.3f}[out]"
    )
    run(["ffmpeg", "-v", "error", "-y", "-i", args.dark, "-i", args.calm, "-i", args.vo, "-filter_complex", flt, "-map", "[out]", "-c:a", "pcm_s16le", args.out_wav])
    preview = str(Path(args.out_wav).with_name(Path(args.out_wav).stem + "_preview.mp3"))
    run(["ffmpeg", "-v", "error", "-y", "-i", args.vo, "-i", args.out_wav,
         "-filter_complex", "[0:a]aformat=channel_layouts=stereo,aresample=48000[v];[v][1:a]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.95[o]",
         "-map", "[o]", "-b:a", "192k", preview])
    print(f"wrote bed: {args.out_wav}\nwrote preview: {preview}")


def cmd_loudnorm(args):
    if os.path.abspath(args.in_mp4) == os.path.abspath(args.out_mp4):
        sys.exit("OUT must differ from IN")
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", args.in_mp4, "-af", f"loudnorm=I={args.lufs}:TP={args.tp}:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    m = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", p.stderr)
    if not m:
        sys.exit("loudnorm analysis failed:\n" + p.stderr[-1000:])
    j = json.loads(m.group(0))
    print(f"measured raw: {j['input_i']} LUFS, peak {j['input_tp']} dBTP")
    af = (
        f"loudnorm=I={args.lufs}:TP={args.tp}:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
        f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=48000"
    )
    run(["ffmpeg", "-v", "error", "-y", "-i", args.in_mp4, "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "256k", args.out_mp4])
    ev = subprocess.run(["ffmpeg", "-hide_banner", "-i", args.out_mp4, "-af", "ebur128=peak=true", "-f", "null", "-"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    for ln in ev.splitlines()[-10:]:
        if "I:" in ln or "Peak:" in ln:
            print("final", ln.strip())


def cmd_audio_remix(args):
    """Fast audio-only remix onto an existing rendered MP4 (-c:v copy) without re-rendering frames."""
    import time

    t0 = time.perf_counter()
    reel = Path(args.reel_dir).resolve()
    html_text = (reel / "index.html").read_text(encoding="utf-8")
    in_mp4 = Path(args.in_mp4).resolve()
    out_mp4 = Path(args.out_mp4).resolve()
    if in_mp4 == out_mp4:
        sys.exit("OUT_MP4 must differ from IN_MP4")

    dur_m = re.search(r'data-duration="([\d.]+)"', html_text)
    comp_dur = float(dur_m.group(1)) if dur_m else ffprobe_duration(str(in_mp4))
    audio_tags = re.findall(r"<audio\b([^>]*)>", html_text, flags=re.I)
    if not audio_tags:
        sys.exit(f"No <audio> tags found in {reel / 'index.html'}")

    def _attr(tag_str: str, key: str, default=None):
        m_attr = re.search(rf'{key}="([^"]*)"', tag_str)
        return m_attr.group(1) if m_attr else default

    inputs = []
    chains = []
    idx = 0
    for tag in audio_tags:
        src_rel = _attr(tag, "src")
        if not src_rel:
            continue
        aud_path = (reel / src_rel).resolve()
        if not aud_path.exists():
            continue
        st = float(_attr(tag, "data-start", "0") or 0)
        ad_s = _attr(tag, "data-duration")
        ms_s = _attr(tag, "data-media-start")
        vol = float(_attr(tag, "data-volume", "1.0") or 1.0)
        ms_val = float(ms_s) if ms_s else 0.0
        trim_part = f"atrim=start={ms_val:.3f}"
        if ad_s:
            trim_part += f":duration={float(ad_s):.3f}"
        delay_ms = max(0, int(round(st * 1000)))
        inputs.extend(["-i", str(aud_path)])
        chains.append(
            f"[{idx}:a]aformat=channel_layouts=stereo,aresample=48000,{trim_part},asetpts=PTS-STARTPTS,"
            f"volume={vol:.4f},adelay={delay_ms}|{delay_ms}[s{idx}]"
        )
        idx += 1

    if not chains:
        sys.exit("No existing <audio> assets resolved on disk.")

    mix_labels = "".join(f"[s{i}]" for i in range(idx))
    chains.append(
        f"{mix_labels}amix=inputs={idx}:normalize=0:duration=longest,atrim=0:{comp_dur:.3f},apad=whole_dur={comp_dur:.3f}[mix]"
    )
    tmp_mix = out_mp4.with_name(out_mp4.stem + "_mix.tmp.wav")
    fc_path = out_mp4.with_name(out_mp4.stem + "_fc.tmp.txt")
    try:
        fc_path.write_text(";\n".join(chains), encoding="utf-8")
        run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex_script", str(fc_path), "-map", "[mix]", "-c:a", "pcm_s16le", str(tmp_mix)])

        p = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", str(tmp_mix), "-af", f"loudnorm=I={args.lufs}:TP={args.tp}:LRA=5:print_format=json", "-f", "null", "-"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        m = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", p.stderr)
        if m:
            j = json.loads(m.group(0))
            ln_af = (
                f"loudnorm=I={args.lufs}:TP={args.tp}:LRA=5:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
                f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=48000"
            )
        else:
            ln_af = f"loudnorm=I={args.lufs}:TP={args.tp}:LRA=5,aresample=48000"

        run([
            "ffmpeg", "-v", "error", "-y", "-i", str(in_mp4), "-i", str(tmp_mix),
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-af", ln_af, "-c:a", "aac", "-b:a", "256k", "-shortest", str(out_mp4),
        ])
    finally:
        tmp_mix.unlink(missing_ok=True)
        fc_path.unlink(missing_ok=True)

    dt = time.perf_counter() - t0
    print(f"audio-remix finished in {dt:.2f} s -> {out_mp4}")


def cmd_cutout(args):
    cutout_py = Path(__file__).resolve().parent / "cutout.py"
    cmd = [sys.executable, str(cutout_py), args.src, args.dst, "--mode", args.mode]
    if args.all:
        cmd.append("--all")
    if args.prefix:
        cmd.extend(["--prefix", args.prefix])
    if args.check:
        cmd.append("--check")
    run(cmd)


def cmd_contact_sheet(args):
    dur = ffprobe_duration(args.video)
    prefix = args.prefix or str(Path(args.video).with_suffix("")) + "_sheet"
    s, n = 0.0, 1
    while s < dur:
        out = f"{prefix}_{n}.jpg"
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(s), "-t", "40", "-i", args.video,
             "-vf", "fps=1,scale=216:384,tile=10x4", "-frames:v", "1", "-q:v", "4", out])
        print(f"wrote {out}")
        s += 40.0
        n += 1


def main():
    ap = argparse.ArgumentParser(description="Cross-platform MM-Reels pipeline helper")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check").set_defaults(func=cmd_check)

    p_new = sub.add_parser("new")
    p_new.add_argument("target_dir")
    p_new.add_argument("--audio", default="")
    p_new.add_argument("--duration", default="")
    p_new.add_argument("--no-vo-master", action="store_true")
    p_new.add_argument("--no-trim", action="store_true", help="Skip automatic opening/trailing silence trim")
    p_new.set_defaults(func=cmd_new)

    p_vm = sub.add_parser("vo-master")
    p_vm.add_argument("in_audio")
    p_vm.add_argument("out_mp3")
    p_vm.add_argument("--lufs", default="-12.0")
    p_vm.add_argument("--tp", default="-1.5")
    p_vm.add_argument("--no-trim", action="store_true", help="Skip automatic opening/trailing silence trim")
    p_vm.set_defaults(func=cmd_vo_master)

    p_tr = sub.add_parser("transcribe")
    p_tr.add_argument("audio")
    p_tr.add_argument("out_dir")
    p_tr.add_argument("--lang", default="auto", choices=["auto", "mr", "hi", "en"])
    p_tr.add_argument("--script", default="")
    p_tr.add_argument("--model", default="openai/whisper-medium")
    p_tr.set_defaults(func=cmd_transcribe)

    p_mb = sub.add_parser("music-bed")
    p_mb.add_argument("dark")
    p_mb.add_argument("calm")
    p_mb.add_argument("vo")
    p_mb.add_argument("switch_s")
    p_mb.add_argument("end_s")
    p_mb.add_argument("out_wav")
    p_mb.add_argument("--calm-start", type=float, default=8.42)
    p_mb.add_argument("--dark-vol", type=float, default=0.12)
    p_mb.add_argument("--calm-vol", type=float, default=0.10)
    p_mb.set_defaults(func=cmd_music_bed)

    p_ln = sub.add_parser("loudnorm")
    p_ln.add_argument("in_mp4")
    p_ln.add_argument("out_mp4")
    p_ln.add_argument("--lufs", default="-12")
    p_ln.add_argument("--tp", default="-1")
    p_ln.set_defaults(func=cmd_loudnorm)

    p_ar = sub.add_parser("audio-remix")
    p_ar.add_argument("reel_dir")
    p_ar.add_argument("in_mp4")
    p_ar.add_argument("out_mp4")
    p_ar.add_argument("--lufs", default="-12")
    p_ar.add_argument("--tp", default="-1")
    p_ar.set_defaults(func=cmd_audio_remix)

    p_cut = sub.add_parser("cutout")
    p_cut.add_argument("src")
    p_cut.add_argument("dst")
    p_cut.add_argument("--mode", choices=["auto", "birefnet", "rembg", "color"], default="auto")
    p_cut.add_argument("--all", action="store_true")
    p_cut.add_argument("--prefix", default="")
    p_cut.add_argument("--check", action="store_true")
    p_cut.set_defaults(func=cmd_cutout)

    p_cs = sub.add_parser("contact-sheet")
    p_cs.add_argument("video")
    p_cs.add_argument("prefix", nargs="?", default="")
    p_cs.set_defaults(func=cmd_contact_sheet)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
