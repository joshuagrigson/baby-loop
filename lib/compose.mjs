// Episode composer. Turns a spec (specs/*.json) into a finished, upload-ready
// MP4 + thumbnail + metadata:
//
//   loop   segments: render ONE beat-synced loop (video + seamless music),
//                    then repeat it losslessly with the concat demuxer
//   story  segments: narrate a picture-book from content/stories
//   rhyme  segments: narrate a Mother Goose rhyme from content/rhymes
//   lesson segments: narrated flashcards from content/lessons.json
//   title  segments: a short title card
//
// Video segments are stream-copied together (one x264 encode per unique loop),
// audio is one continuous WAV, and everything is muxed once at the end.
import fs from 'node:fs';
import path from 'node:path';
import { getScene } from './scenes/index.mjs';
import { renderVideo } from './render.mjs';
import { renderMusic, encodeWav, decodeWav, resample, snapBpm, SR } from './music.mjs';
import { speakAll, ensureVoice } from './tts.mjs';
import { SONGS } from './songs.mjs';
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import { run } from './ffmpeg.mjs';
import { loadStory, loadRhyme, lessonItems, loadJson } from './content.mjs';
import { renderThumbnail } from './thumbnail.mjs';
import { buildMetadata } from './metadata.mjs';
import { PALETTES, getTheme } from './palette.mjs';
import { captionPill, roundRect, FONT_DISPLAY } from './draw.mjs';

// ---- karaoke words for sing-alongs ------------------------------------------
// Syllables per written word (vowel groups; silent final e except -le): twinkle 2,
// above 2, are 1, high 1, diamond 2. If a line's count doesn't match its notes the
// words are spread evenly instead, so a miscount never desyncs the whole line.
export function syllableCount(word) {
  const w = word.toLowerCase().replace(/[^a-z]/g, '');
  if (!w) return 0;
  if (w.length <= 2) return 1;
  let s = w.replace(/(?:[^laeiouy]e)$/, (m) => m[0]).replace(/igh/g, 'i');
  const groups = s.match(/[aeiouy]+/g) || [];
  let n = groups.length;
  if (/[^aeiouy]le$/.test(w) && !/[aeiouy]le$/.test(w)) n = Math.max(n, groups.length);
  return Math.max(1, n);
}
const noteBeats = (notes) => notes.split(/\s+/).filter(Boolean).map((tok) => { const [, d] = tok.split(':'); const [p, q] = d.split('/'); return Number(p) / Number(q || 1); });

export function karaokeTiming(song, beat, name = '') {
  const out = [];
  let b0 = 0;
  for (const l of song.lines) {
    const beats = noteBeats(l.notes);
    const words = l.text.replace('{name}', name).split(/\s+/).filter(Boolean);
    let counts = words.map(syllableCount);
    if (counts.reduce((a, c) => a + c, 0) !== beats.length) {
      const per = beats.length / words.length;
      counts = words.map((_, i) => Math.round((i + 1) * per) - Math.round(i * per));
    }
    let k = 0, b = b0;
    const ws = words.map((w, i) => {
      const t0 = b * beat;
      for (let j = 0; j < counts[i]; j++) b += beats[k++] || 0;
      return { w: i === 0 ? w.charAt(0).toUpperCase() + w.slice(1) : w, t0, t1: b * beat };
    });
    const lineBeats = beats.reduce((a, x) => a + x, 0);
    out.push({ words: ws, t0: b0 * beat, t1: (b0 + lineBeats) * beat });
    b0 += lineBeats;
  }
  return out;
}

// One line in a pill; the word being sung is orange, sung words dark, the rest soft.
export function karaokePill(ctx, line, t, W, H, { y = H * 0.86, size = H * 0.075 } = {}) {
  ctx.save();
  let s = size;
  const setFont = () => (ctx.font = `700 ${s}px ${FONT_DISPLAY}`);
  setFont();
  const gap = () => ctx.measureText(' ').width;
  const width = () => line.words.reduce((a, w, i) => a + ctx.measureText(w.w).width + (i ? gap() : 0), 0);
  while (width() > W * 0.84 && s > 20) { s *= 0.93; setFont(); }
  const tw = width(), pw = tw + s * 1.5, ph = s * 1.84, left = W / 2 - pw / 2, top = y - ph / 2;
  ctx.save();
  ctx.shadowColor = 'rgba(30,20,60,0.28)'; ctx.shadowBlur = s * 0.55; ctx.shadowOffsetY = s * 0.16;
  roundRect(ctx, left, top, pw, ph, ph / 2, '#ffffff');
  ctx.restore();
  ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
  let x = W / 2 - tw / 2;
  for (const [i, w] of line.words.entries()) {
    if (i) x += gap();
    const now = t >= w.t0 - 0.06 && t < w.t1 - 0.06, done = t >= w.t1 - 0.06;
    ctx.fillStyle = now ? '#ff6a1a' : done ? '#2b2b3a' : '#a7a2bd';
    ctx.fillText(w.w, x, y + s * 0.04);
    x += ctx.measureText(w.w).width;
  }
  ctx.restore();
}

const fmtTime = (s) => { s = Math.round(s); const m = Math.floor(s / 60), r = s % 60; return `${m}:${String(r).padStart(2, '0')}`; };

// ---- ordinals (for personalised birthday cards: "2nd" on screen, "second" spoken) ----
const ORD_WORDS = ['zeroth', 'first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh', 'twelfth', 'thirteenth', 'fourteenth', 'fifteenth', 'sixteenth', 'seventeenth', 'eighteenth', 'nineteenth'];
const TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];
const TENS_ORD = ['', '', 'twentieth', 'thirtieth', 'fortieth', 'fiftieth', 'sixtieth', 'seventieth', 'eightieth', 'ninetieth'];
export function ordinalWord(n) {
  n = Math.round(n);
  if (n < 20) return ORD_WORDS[n] || `${n}th`;
  if (n < 100) return n % 10 === 0 ? TENS_ORD[n / 10] : `${TENS[Math.floor(n / 10)]}-${ORD_WORDS[n % 10]}`;
  return `${n}th`;
}
export function ordinalDigits(n) {
  n = Math.round(n);
  const r = n % 100, suffix = r >= 11 && r <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th';
  return `${n}${suffix}`;
}

// ---- audio helpers ----------------------------------------------------------
function tileBed(m, seconds) {
  const n = Math.round(seconds * SR), L = new Float32Array(n), R = new Float32Array(n);
  for (let i = 0; i < n; i++) { const j = i % m.samples; L[i] = m.L[j]; R[i] = m.R[j]; }
  return { L, R, n };
}

// Bed under narration: gain envelope dips around each clip, clips are added on top.
function mixNarration(bed, clips, { bedGain = 0.3, duckGain = 0.1, narrGain = 0.9, rampS = 0.35 } = {}) {
  const n = bed.n;
  const target = new Float32Array(n).fill(bedGain);
  for (const c of clips) {
    const a = Math.max(0, Math.round((c.at - 0.4) * SR)), b = Math.min(n, Math.round((c.at + c.mono.length / SR + 0.6) * SR));
    for (let i = a; i < b; i++) target[i] = duckGain;
  }
  // smooth: forward + backward one-pole
  const k = 1 / (rampS * SR);
  let g = bedGain;
  for (let i = 0; i < n; i++) { g += (target[i] - g) * k; target[i] = g; }
  g = target[n - 1];
  for (let i = n - 1; i >= 0; i--) { g += (target[i] - g) * k; target[i] = Math.min(target[i], g); }
  for (let i = 0; i < n; i++) { bed.L[i] *= target[i]; bed.R[i] *= target[i]; }
  for (const c of clips) {
    const start = Math.round(c.at * SR);
    let peak = 0; for (let i = 0; i < c.mono.length; i++) peak = Math.max(peak, Math.abs(c.mono[i]));
    const gg = narrGain * Math.min(1, 0.8 / (peak || 1));
    for (let i = 0, j = start; i < c.mono.length && j < n; i++, j++) { const v = c.mono[i] * gg; bed.L[j] += v; bed.R[j] += v; }
  }
  return bed;
}

function loadClip(wavPath) {
  const w = decodeWav(fs.readFileSync(wavPath));
  return resample(w.mono, w.sampleRate, SR);
}

// The concat demuxer resolves relative paths against the LIST file, so always write absolute ones.
function writeConcatList(file, entries) {
  fs.writeFileSync(file, entries.map((e) => `file '${path.resolve(e.path).replace(/'/g, "'\\''")}'`).join('\n') + '\n');
}

// ---- segment builders -------------------------------------------------------
export async function composeEpisode(specOrPath, { outDir, preview = false, log = console.log } = {}) {
  const spec = typeof specOrPath === 'string' ? loadJson(specOrPath) : specOrPath;
  const width = preview ? 640 : spec.width || 1920;
  const height = preview ? 360 : spec.height || 1080;
  const fps = preview ? 15 : spec.fps || 30;
  const work = path.join(outDir, 'work');
  fs.mkdirSync(work, { recursive: true });
  const tts = { cacheDir: spec.ttsCacheDir || path.join(outDir, '..', '.tts-cache'), voice: spec.voice, provider: spec.ttsProvider, lengthScale: spec.speechRate || 1.12 };
  const enc = { preset: preview ? 'ultrafast' : spec.preset || 'medium', crf: preview ? 28 : spec.crf || 18 };
  const roundUp = (sec) => Math.ceil(sec * fps - 1e-9) / fps;
  const baseSeed = spec.seed ?? 7;
  // Personalisation: spec.name (or --name) fills {name} tokens in titles, captions,
  // story/rhyme text and narration. Without a name, "{name}" phrases collapse to
  // their generic form ("Happy Birthday, {name}!" → "Happy Birthday!").
  // Tokens: {name} · {ordinal} ("2nd") · {ordinalWord} ("second"), from spec.age.
  // Spoken text (TTS) goes through personalizeSpoken(): the name becomes
  // spec.sayName when given (a phonetic spelling, e.g. Siobhan → "Shivawn") and
  // {ordinal} is always the word form. Without an age, "{ordinal}" collapses
  // ("Happy {ordinal} Birthday, {name}!" → "Happy Birthday, Mila!").
  const NAME = (spec.name || '').trim();
  const SAY_NAME = (spec.sayName || '').trim() || NAME;
  const AGE = Number(spec.age) > 0 && Number.isFinite(Number(spec.age)) ? Math.round(Number(spec.age)) : null;
  const ORD = AGE ? ordinalDigits(AGE) : '', ORD_WORD = AGE ? ordinalWord(AGE) : '';
  const fill = (str, name, ordinal) => {
    if (str == null) return str;
    str = String(str);
    str = AGE ? str.replace(/\{ordinal(Word)?\}/gi, (_, w) => (w ? ORD_WORD : ordinal)) : str.replace(/\s*\{ordinal(Word)?\}\s*/gi, ' ');
    if (name) str = str.replace(/\{name\}/gi, name);
    else str = str.replace(/,\s*\{name\}/gi, '').replace(/\{name\}'s\s*/gi, '').replace(/\s*\{name\}\s*/gi, ' ');
    return str.replace(/\s+([!?.,])/g, '$1').replace(/ {2,}/g, ' ').replace(/^\s*,\s*/, '').trim();
  };
  const personalize = (str) => fill(str, NAME, ORD);
  const personalizeSpoken = (str) => fill(str, SAY_NAME, ORD_WORD);
  if (NAME) {
    if (!spec.title || !/\{name\}/i.test(spec.title)) spec.title = spec.title ? `${spec.title} · for ${NAME}` : `For ${NAME}`;
    spec.title = personalize(spec.title);
    if (spec.thumbnailText) spec.thumbnailText = personalize(spec.thumbnailText);
    if (spec.hook) spec.hook = personalize(spec.hook);
  } else if (spec.title) spec.title = personalize(spec.title);

  const segments = [];
  const pieces = []; // segments + transitions, in order, for concat
  let cursor = 0;
  const transition = spec.transitions === undefined ? 'fade' : spec.transitions; // 'fade' | 'none'
  for (let i = 0; i < spec.segments.length; i++) {
    const seg = spec.segments[i];
    const tag = `seg-${String(i).padStart(2, '0')}`;
    const seed = seg.seed ?? baseSeed * 31 + i;
    const t0 = Date.now();
    let r;
    if (seg.type === 'loop' || !seg.type) r = await buildLoop({ seg, tag, seed });
    else if (seg.type === 'story') r = await buildStory({ seg, tag, seed });
    else if (seg.type === 'rhyme') r = await buildRhyme({ seg, tag, seed });
    else if (seg.type === 'lesson') r = await buildLesson({ seg, tag, seed });
    else if (seg.type === 'title') r = await buildTitle({ seg, tag, seed });
    else if (seg.type === 'song') r = await buildSong({ seg, tag, seed });
    else throw new Error(`Unknown segment type "${seg.type}" at index ${i}`);
    if (transition !== 'none' && segments.length) {
      const prev = segments[segments.length - 1];
      const tr = await buildTransition({ prev, next: r, tag: `tr-${String(i).padStart(2, '0')}` });
      cursor += tr.seconds;
      pieces.push(tr);
    }
    r.start = cursor; r.index = i; r.type = seg.type || 'loop';
    cursor += r.seconds;
    segments.push(r);
    pieces.push(r);
    log(`  ${tag} ${r.label.padEnd(28)} ${fmtTime(r.seconds).padStart(6)}  (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
  }

  // ---- concat + mux (video stream-copied; audio loudness-normalised to -16 LUFS, 4 s tail fade)
  const vlist = path.join(work, 'video.txt'), alist = path.join(work, 'audio.txt');
  writeConcatList(vlist, pieces.flatMap((s) => (s.videoEntries || [s.video]).map((p) => ({ path: p }))));
  writeConcatList(alist, pieces.flatMap((s) => (s.audioEntries || [s.audio]).map((p) => ({ path: p }))));
  const total = cursor;
  const final = path.join(outDir, `${spec.id || 'episode'}${preview ? '-preview' : ''}.mp4`);
  const fadeStart = Math.max(0, total - 4);
  // Both concat lists feed the mux directly (video stream-copied, audio encoded once).
  await run(['-y', '-f', 'concat', '-safe', '0', '-i', vlist, '-f', 'concat', '-safe', '0', '-i', alist, '-map', '0:v:0', '-map', '1:a:0',
    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', '44100', '-ac', '2',
    '-af', `loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=out:st=${fadeStart.toFixed(3)}:d=4`, '-shortest', '-movflags', '+faststart', final]);
  for (const s of segments) delete s._loopAudio;

  // ---- thumbnail + metadata + manifest
  const thumb = path.join(outDir, 'thumbnail.png');
  renderThumbnail({ spec, segments, out: thumb, totalSeconds: total });
  const meta = buildMetadata({ spec, segments, totalSeconds: total });
  fs.writeFileSync(path.join(outDir, 'meta.json'), JSON.stringify(meta, null, 2));
  const manifest = { id: spec.id, file: final, thumbnail: thumb, seconds: total, width, height, fps, segments: segments.map(({ video, audio, videoEntries, audioEntries, ...s }) => s) };
  fs.writeFileSync(path.join(outDir, 'episode.json'), JSON.stringify(manifest, null, 2));
  return { final, thumb, meta, manifest };

  // ---- "say": spoken lines over any segment --------------------------------
  // seg.say = ["Happy birthday, {name}!", ...] or [{ text, at }] where `at` is
  // seconds from the segment start (negative = the line ENDS that many seconds
  // before the segment ends). Plain strings are spread evenly over the segment.
  // Text goes through personalizeSpoken() and is mixed over the music with the
  // same ducking mixNarration() uses for story pages.
  function sayLines(list) {
    if (!list) return [];
    return (Array.isArray(list) ? list : [list])
      .map((l) => (typeof l === 'string' ? { text: l } : { ...l }))
      .map((l) => ({ ...l, text: personalizeSpoken(l.text) }))
      .filter((l) => l.text);
  }
  async function speakLines(lines) {
    if (!lines.length) return [];
    const spoken = await speakAll(lines.map((l) => l.text), tts);
    return lines.map((l, k) => ({ ...l, mono: loadClip(spoken[k].out), seconds: spoken[k].seconds }));
  }
  // Place clips inside [0, seconds]: pinned ones at their `at`, the rest spread
  // evenly from `lead` to `seconds - tail`; never overlapping, never past the end.
  function placeClips(clips, seconds, { lead = 1.0, tail = 1.5, gap = 0.6 } = {}) {
    const free = clips.filter((c) => c.at === undefined), pinned = clips.filter((c) => c.at !== undefined);
    const span = Math.max(0, seconds - lead - tail);
    free.forEach((c, k) => { c.at = free.length === 1 ? lead : lead + Math.max(0, span - c.seconds) * (k / (free.length - 1)); });
    for (const c of pinned) if (c.at < 0) c.at = seconds + c.at - c.seconds;
    const all = [...pinned, ...free].map((c) => ({ ...c, at: Math.min(Math.max(0, c.at), Math.max(0, seconds - c.seconds - 0.2)) })).sort((a, b) => a.at - b.at);
    const out = [];
    let end = -Infinity;
    for (const c of all) {
      c.at = Math.max(c.at, end + gap);
      if (c.at + c.seconds > seconds) { log(`  (say: dropped "${c.text}" — segment too short)`); continue; }
      out.push(c); end = c.at + c.seconds;
    }
    return out;
  }
  function saySummary(clips) { return clips.map((c) => ({ text: c.text, at: +c.at.toFixed(2) })); }

  // ---- builders (closures over width/height/fps/etc.) ----------------------
  async function buildLoop({ seg, tag, seed }) {
    const scene = getScene(seg.scene);
    const mode = seg.music || scene.defaults.music || 'dance';
    const bpm = snapBpm(seg.bpm || scene.defaults.bpm || 100, fps);
    const music = renderMusic({ mode, bpm, melody: seg.melody || 'generated', seed, fps });
    const loopSec = music.seconds;
    const frames = Math.round(loopSec * fps);
    if (Math.abs(frames / fps - loopSec) > 1e-6) throw new Error(`loop not frame-aligned: ${loopSec}s @ ${fps}fps`);
    const loopMp4 = path.join(work, `${tag}-loop.mp4`), loopWav = path.join(work, `${tag}-loop.wav`);
    const options = { ...(seg.options || {}), palette: seg.palette || seg.options?.palette || scene.defaults.palette, theme: seg.theme || seg.options?.theme || spec.theme || null };
    await renderVideo({ scene, seconds: loopSec, out: loopMp4, fps, width, height, seed, bpm, options, ...enc });
    fs.writeFileSync(loopWav, encodeWav(music.L, music.R));
    const minutes = preview ? Math.min(seg.minutes || 1, (loopSec * 2) / 60) : seg.minutes || 3;
    const repeat = Math.max(1, Math.ceil((minutes * 60) / loopSec));
    // No per-segment intermediate files: the final concat lists the loop itself
    // `repeat` times, so an 8-hour sleep video costs one loop + one final mux on disk.
    const video = loopMp4, audio = loopWav;
    const videoEntries = Array.from({ length: repeat }, () => loopMp4), audioEntries = Array.from({ length: repeat }, () => loopWav);
    const seconds = repeat * loopSec;
    const info = { label: seg.label || scene.name, scene: scene.id, seed, bpm, options, mode, music: music.melody, loopSeconds: loopSec, repeat, ageBand: scene.ageBand, _loopAudio: music };
    const says = sayLines(seg.say);
    if (says.length) {
      // Spoken lines over the loop: the music can't be concat-repeated any more,
      // so tile it to the full segment length, duck it under each line and write
      // one segment WAV. Video still repeats the single loop losslessly.
      // evenly spaced lines stay clear of the episode's 4 s tail fade on the last segment
      const clips = placeClips(await speakLines(says), seconds, { tail: seg === spec.segments[spec.segments.length - 1] ? 4.5 : 1.5 });
      const bed = tileBed(music, seconds);
      mixNarration(bed, clips, { bedGain: 1, duckGain: seg.duck ?? (mode === 'lullaby' ? 0.35 : 0.28), narrGain: seg.sayGain ?? (mode === 'lullaby' ? 0.8 : 1) });
      const segWav = path.join(work, `${tag}.wav`);
      fs.writeFileSync(segWav, encodeWav(bed.L, bed.R));
      return { video, audio: segWav, videoEntries, seconds, ...info, narrated: true, say: saySummary(clips) };
    }
    return { video, audio, videoEntries, audioEntries, seconds, ...info };
  }

  // Soft chapter change: the last frame of `prev` fades to white while its music
  // fades out, then the first frame of `next` fades in from white. 0.8 s total,
  // encoded once, so the loops themselves stay untouched and repeat cleanly.
  async function buildTransition({ prev, next, tag }) {
    const dur = roundUp(preview ? 0.5 : 0.8), half = dur / 2;
    const fa = path.join(work, `${tag}-a.png`), fb = path.join(work, `${tag}-b.png`);
    await run(['-y', '-sseof', '-0.08', '-i', prev.video, '-frames:v', '1', '-update', '1', fa]);
    await run(['-y', '-i', next.video, '-frames:v', '1', '-update', '1', fb]);
    const { loadImage } = await import('@napi-rs/canvas');
    const [ia, ib] = await Promise.all([loadImage(fa), loadImage(fb)]);
    const ease = (u) => u * u * (3 - 2 * u);
    const scene = {
      id: 'transition', init: () => ({}),
      draw(ctx, t, _s, { W, H }) {
        if (t < half) { ctx.drawImage(ia, 0, 0, W, H); ctx.fillStyle = `rgba(255,255,255,${ease(t / half)})`; }
        else { ctx.drawImage(ib, 0, 0, W, H); ctx.fillStyle = `rgba(255,255,255,${1 - ease((t - half) / half)})`; }
        ctx.fillRect(0, 0, W, H);
      },
    };
    const video = path.join(work, `${tag}.mp4`), audio = path.join(work, `${tag}.wav`);
    await renderVideo({ scene, seconds: dur, out: video, fps, width, height, seed: 1, bpm: 60, ...enc });
    // audio: prev's music continues (a loop is seamless, so its start IS its continuation) and fades out; then silence
    const n = Math.round(dur * SR), L = new Float32Array(n), R = new Float32Array(n);
    const m = prev._loopAudio;
    if (m) {
      const nf = Math.round(half * SR);
      for (let i = 0; i < nf; i++) { const g = 1 - i / nf; L[i] = m.L[i % m.samples] * g; R[i] = m.R[i % m.samples] * g; }
    }
    fs.writeFileSync(audio, encodeWav(L, R));
    return { video, audio, seconds: dur, label: '(transition)', type: 'transition' };
  }

  async function renderPages({ tag, seed, pages, bedMode, bpm, melody, clips, label, sceneId = 'story', bedGain = 0.28 }) {
    const total = pages[pages.length - 1].end;
    const scene = getScene(sceneId);
    const video = path.join(work, `${tag}.mp4`), audio = path.join(work, `${tag}.wav`);
    await renderVideo({ scene, seconds: total, out: video, fps, width, height, seed, bpm, options: { pages }, ...enc });
    const music = renderMusic({ mode: bedMode, bpm: snapBpm(bpm, fps), melody, seed, fps });
    const bed = tileBed(music, total);
    mixNarration(bed, clips, { bedGain, duckGain: bedGain * 0.35 });
    fs.writeFileSync(audio, encodeWav(bed.L, bed.R));
    return { video, audio, seconds: total, label, scene: sceneId, seed, bpm, music: music.melody, pages: pages.length, narrated: clips.length > 0 };
  }

  // Sung song: the music box plays the tune once, then the narrator SINGS it
  // (lib/sing.py: Piper syllables re-pitched onto the notes with a WORLD vocoder)
  // with the child's name on its own notes. Picture = a party scene for the whole song.
  async function buildSong({ seg, tag, seed }) {
    const song = SONGS[seg.song || 'happy-birthday'];
    if (!song) throw new Error(`unknown song "${seg.song}"`);
    if (seg.vocal === false) return buildSingAlong({ seg, tag, seed, song });
    const bpm = snapBpm(seg.bpm || 96, fps);
    const beat = 60 / bpm;
    const music = renderMusic({ mode: seg.music || 'learn', bpm, melody: song.melody, seed, fps });
    const passS = music.seconds;                       // one pass of the tune, frame-aligned
    const instrumental = seg.instrumental === false ? 0 : 1;
    const nameSung = NAME ? personalizeSpoken('{name}') : song.noName;
    // l.sing = how the singer says it ("lie kah" for "like a"); l.text = the words on screen
    const lines = song.lines.map((l) => ({ text: (l.sing || l.text).replace('{name}', nameSung), notes: l.notes, ...(l.mode ? { mode: l.mode } : {}), ...(l.text.includes('{name}') && NAME ? { name: true } : {}) }));
    const voice = await ensureVoice(spec.voice);
    const leadS = 0.35;
    const singSpec = { voice, bpm, transpose: seg.transpose ?? -12, lead: leadS, sampleRate: SR, segments: lines, expect: NAME || '', ...(song.hold ? { hold: true } : {}) };
    const key = crypto.createHash('sha1').update(JSON.stringify(singSpec)).digest('hex').slice(0, 16);
    const cacheDir = spec.ttsCacheDir || path.join(outDir, '..', '.tts-cache');
    fs.mkdirSync(cacheDir, { recursive: true });
    const vocalWav = path.join(cacheDir, `sing-${key}.wav`);
    if (!fs.existsSync(vocalWav)) {
      // with a name, sing_qa.py renders several takes and keeps the one where speech recognition hears the name best
      const script = NAME && seg.qa !== false ? 'sing_qa.py' : 'sing.py';
      const r = spawnSync('python3', [path.join(path.dirname(new URL(import.meta.url).pathname), script)], { input: JSON.stringify({ ...singSpec, out: vocalWav }), encoding: 'utf8', maxBuffer: 1 << 24 });
      if (r.status !== 0) throw new Error(`${script} failed: ${(r.stderr || '').slice(-600)}`);
      try { const q = JSON.parse(r.stdout).qa; if (q) { fs.writeFileSync(vocalWav + '.qa.json', JSON.stringify(q, null, 2)); log(`  sung name QA: ${q.chosen && JSON.stringify(q.chosen)} · heard "${q.heard || ''}" · score ${q.score ?? '—'}`); } } catch { /* QA report is optional */ }
    }
    const vocal = loadClip(vocalWav);
    const vocalStart = instrumental * passS - leadS;   // first syllable lands on beat 1 of the sung pass
    const total = roundUp(instrumental * passS + passS + Math.max(1.5, beat * 2));
    const bed = tileBed(music, total);
    // under the voice: the same arrangement with the tune and shaker pulled back
    // (seg.accompaniment: { melodyGain, percGain }), so consonants are not masked
    if (seg.accompaniment) {
      const acc = tileBed(renderMusic({ mode: seg.music || 'learn', bpm, melody: song.melody, seed, fps, ...seg.accompaniment }), total);
      const x0 = Math.max(0, Math.round((instrumental * passS - 0.4) * SR)), xf = Math.round(0.4 * SR);
      for (let i = x0; i < bed.n; i++) { const g = Math.min(1, (i - x0) / xf); bed.L[i] = bed.L[i] * (1 - g) + acc.L[i] * g; bed.R[i] = bed.R[i] * (1 - g) + acc.R[i] * g; }
    }
    // music at full level for the instrumental pass, dipped under the voice, voice on top
    const dip = seg.bedUnderVoice ?? 0.55, rampN = Math.round(0.4 * SR), v0 = Math.max(0, Math.round(vocalStart * SR));
    for (let i = 0; i < bed.n; i++) {
      const g = i < v0 - rampN ? 1 : i < v0 ? 1 - (1 - dip) * ((i - (v0 - rampN)) / rampN) : dip;
      bed.L[i] *= g; bed.R[i] *= g;
      const j = i - v0;
      if (j >= 0 && j < vocal.length) { const x = vocal[j] * (seg.voiceGain ?? 0.95); bed.L[i] += x; bed.R[i] += x; }
    }
    const audio = path.join(work, `${tag}.wav`);
    fs.writeFileSync(audio, encodeWav(bed.L, bed.R));
    const scene = getScene(seg.scene || 'dancing-fruits');
    const video = path.join(work, `${tag}.mp4`);
    const options = { ...(seg.options || {}), palette: seg.palette || scene.defaults.palette, theme: seg.theme || spec.theme || null };
    // Sing-along words ("lyrics": true): each line shows from just before its first
    // note to the start of the next line, on the beat grid of the sung pass.
    let overlay = null;
    if (seg.lyrics) {
      const beatsOf = (notes) => notes.split(/\s+/).filter(Boolean).reduce((a, tok) => { const [n, d] = tok.split(':'); const [p, q] = d.split('/'); return a + Number(p) / Number(q || 1); }, 0);
      const sungAt = instrumental * passS;
      let b = 0;
      const shown = [];
      for (const [k, l] of lines.entries()) { const lb = beatsOf(l.notes); shown.push({ text: song.lines[k].text.replace('{name}', NAME ? personalize('{name}') : song.noName || ''), t0: sungAt + b * beat - 0.3, t1: sungAt + (b + lb) * beat - 0.3 }); b += lb; }
      const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
      overlay = (ctx, t, W, H) => {
        const cur = shown.find((s) => t >= s.t0 && t < s.t1);
        if (cur) captionPill(ctx, cap(cur.text), W, H, { y: H * 0.86, size: H * 0.075 });
        else if (t < sungAt - 0.3) captionPill(ctx, 'Sing along!', W, H, { y: H * 0.86, size: H * 0.06, alpha: Math.min(1, t / 0.6) });
      };
    }
    await renderVideo({ scene, seconds: total, out: video, fps, width, height, seed, bpm, options, overlay, ...enc });
    return { video, audio, seconds: total, label: personalize(seg.label || (NAME ? `${song.title}, ${NAME}` : song.title)), scene: scene.id, seed, bpm, music: music.melody, sung: true, narrated: true, ageBand: scene.ageBand };
  }

  // Music-box sing-along (no singer): the tune plays `passes` times (default 3) and the
  // words light up word by word on the notes, karaoke style, so a grown-up can sing.
  // Chosen 2026-11-04 after the synthetic singer failed Joshua's listen test.
  async function buildSingAlong({ seg, tag, seed, song }) {
    const bpm = snapBpm(seg.bpm || 96, fps);
    const beat = 60 / bpm;
    const music = renderMusic({ mode: seg.music || 'learn', bpm, melody: song.melody, seed, fps });
    const passS = music.seconds;
    const passes = seg.passes || 3;
    const wordsFrom = seg.wordsFrom ?? 0;           // pass index where words start showing
    const total = roundUp(passes * passS + Math.max(1.5, beat * 2));
    const bed = tileBed(music, total);
    const audio = path.join(work, `${tag}.wav`);
    fs.writeFileSync(audio, encodeWav(bed.L, bed.R));
    const scene = getScene(seg.scene || 'dancing-fruits');
    const video = path.join(work, `${tag}.mp4`);
    const options = { ...(seg.options || {}), palette: seg.palette || scene.defaults.palette, theme: seg.theme || spec.theme || null };
    const timed = karaokeTiming(song, beat, NAME ? personalize('{name}') : song.noName || '');
    const overlay = (ctx, t, W, H) => {
      const p = Math.floor(t / passS), tp = t - p * passS;
      if (p >= passes) return;
      if (p < wordsFrom) { captionPill(ctx, p === 0 ? 'Listen first…' : 'Sing along!', W, H, { y: H * 0.86, size: H * 0.06 }); return; }
      const line = timed.find((l) => tp >= l.t0 - 0.35 && tp < l.t1 - 0.35);
      if (line) karaokePill(ctx, line, tp, W, H);
      else if (p + 1 < passes || tp < timed[0].t0) karaokePill(ctx, timed[0], -1, W, H);   // the tune's tail: next pass's first line, unlit
    };
    await renderVideo({ scene, seconds: total, out: video, fps, width, height, seed, bpm, options, overlay, ...enc });
    return { video, audio, seconds: total, label: personalize(seg.label || `${song.title} (sing-along)`), scene: scene.id, seed, bpm, music: music.melody, ageBand: scene.ageBand };
  }

  async function buildTitle({ seg, tag, seed }) {
    let seconds = roundUp(seg.seconds || 4);
    // spoken lines over the card, one after another from 0.7 s; the card grows to fit them
    const lead = 0.7, gap = 0.5;
    let clips = await speakLines(sayLines(seg.say));
    if (clips.length) {
      let t = lead;
      for (const c of clips) if (c.at === undefined) { c.at = t; t += c.seconds + gap; }
      seconds = Math.max(seconds, roundUp(t - gap + 1.0));
      clips = placeClips(clips, seconds, { lead, gap });
    }
    const theme = getTheme(seg.theme || spec.theme);
    const bgByTheme = { halloween: 'night', christmas: 'night', winter: 'sky', valentines: 'sunny', easter: 'meadow', spring: 'meadow', summer: 'ocean', thanksgiving: 'forest', birthday: 'sunny' };
    const pages = [{
      title: personalize(seg.text || (NAME && theme?.id === 'birthday' ? 'Happy Birthday, {name}!' : null) || theme?.title || spec.title), caption: personalize(seg.caption) || (NAME && theme?.id === 'birthday' ? `${NAME}'s party` : theme ? theme.name : ''),
      scene: seg.scene || { background: theme ? bgByTheme[theme.id] : 'sunny', props: seg.props || (theme ? theme.confetti.slice(0, 3) : ['🍓', '🍊', '🫐']), motion: 'bounce' },
      start: 0, end: seconds,
    }];
    const r = await renderPages({ tag, seed, pages, bedMode: seg.music || 'learn', bpm: seg.bpm || 96, melody: seg.melody || 'generated', clips, label: seg.label || 'Title', bedGain: 0.35 });
    return clips.length ? { ...r, say: saySummary(clips) } : r;
  }

  async function buildStory({ seg, tag, seed }) {
    const story = loadStory(seg.story);
    const lines = story.pages.map((p) => personalize(p.text));
    const spoken = await speakAll(story.pages.map((p) => personalizeSpoken(p.text)), tts);
    const lead = 0.9, gap = seg.pause ?? 1.5, minPage = seg.minPage ?? 4.5;
    const pages = [], clips = [];
    let t = 0;
    // seg.say → dedication on the title page, seg.sayEnd → on "The End" page; both cards grow to fit.
    // `after` = quiet time kept after the last line (4.5 s on the end card so the
    // goodnight finishes before the episode's 4 s fade-out).
    const sequence = (list, from, minSec, after = 1.5) => {
      let tt = from;
      for (const c of list) if (c.at === undefined) { c.at = tt; tt += c.seconds + 0.5; }
      return Math.max(minSec, roundUp(list.length ? tt - 0.5 + after : 0));
    };
    const intro = await speakLines(sayLines(seg.say)), outro = await speakLines(sayLines(seg.sayEnd));
    const titleSec = sequence(intro, lead, roundUp(preview ? 2.5 : 4));
    pages.push({ title: personalize(seg.title || story.title), caption: personalize(seg.caption) || (NAME ? `A story for ${NAME}` : 'Story time'), scene: story.pages[0].scene, start: 0, end: titleSec });
    clips.push(...intro);
    t = titleSec;
    story.pages.forEach((p, k) => {
      const dur = roundUp(Math.max(minPage, lead + spoken[k].seconds + gap));
      pages.push({ ...p, text: lines[k], caption: personalize(p.caption), start: t, end: t + dur });
      clips.push({ at: t + lead, mono: loadClip(spoken[k].out) });
      t += dur;
    });
    const endSec = sequence(outro, lead, roundUp(preview ? 2.5 : 5), 4.5);
    for (const c of outro) c.at += t;
    pages.push({ title: 'The End', caption: personalize(seg.endCaption) || story.moral || '', scene: { ...story.pages[story.pages.length - 1].scene, motion: 'sway' }, start: t, end: t + endSec });
    clips.push(...outro);
    const r = await renderPages({ tag, seed, pages, bedMode: seg.music || 'lullaby', bpm: seg.bpm || 66, melody: seg.melody || 'brahms', clips, label: seg.label || story.title });
    return intro.length || outro.length ? { ...r, say: saySummary([...intro, ...outro]) } : r;
  }

  async function buildRhyme({ seg, tag, seed }) {
    const rhyme = loadRhyme(seg.rhyme);
    const per = seg.linesPerPage || 2;
    const groups = [];
    for (let i = 0; i < rhyme.lines.length; i += per) groups.push(rhyme.lines.slice(i, i + per));
    const spoken = await speakAll(groups.map((g) => g.join(' ')), tts);
    const lead = 0.8, gap = seg.pause ?? 1.2, minPage = seg.minPage ?? 4;
    const pages = [], clips = [];
    const titleSec = roundUp(preview ? 2 : 3.5);
    pages.push({ title: rhyme.title, caption: 'Mother Goose', scene: rhyme.scene, start: 0, end: titleSec });
    let t = titleSec;
    groups.forEach((g, k) => {
      const dur = roundUp(Math.max(minPage, lead + spoken[k].seconds + gap));
      pages.push({ caption: g.join('\n'), scene: { ...rhyme.scene, motion: k % 2 ? 'bounce' : rhyme.scene?.motion || 'sway' }, start: t, end: t + dur });
      clips.push({ at: t + lead, mono: loadClip(spoken[k].out) });
      t += dur;
    });
    return renderPages({ tag, seed, pages, bedMode: seg.music || 'learn', bpm: seg.bpm || 96, melody: seg.melody || rhyme.melody || 'generated', clips, label: seg.label || rhyme.title });
  }

  async function buildLesson({ seg, tag, seed }) {
    const items = lessonItems(seg.lesson, { limit: preview ? Math.min(seg.limit || 4, 4) : seg.limit || 0, hexes: PALETTES.primary.pops });
    const narrate = seg.narrate !== false;
    const spoken = narrate ? await speakAll(items.map((i) => i.say), tts) : [];
    const longest = spoken.reduce((m, s) => Math.max(m, s.seconds), 0);
    const perCard = roundUp(Math.max(seg.perCard || 5, 0.6 + longest + 1.4));
    const scene = getScene('flashcards');
    const total = perCard * items.length;
    const bpm = snapBpm(seg.bpm || scene.defaults.bpm, fps);
    const video = path.join(work, `${tag}.mp4`), audio = path.join(work, `${tag}.wav`);
    const options = { items, perCard, palette: seg.palette || 'primary', theme: seg.theme || spec.theme || null };
    const r = await renderVideo({ scene, seconds: total, out: video, fps, width, height, seed, bpm, options, ...enc });
    const clips = narrate ? r.state.cues.map((c, k) => ({ at: c.t, mono: loadClip(spoken[k].out) })) : [];
    const music = renderMusic({ mode: seg.music || 'learn', bpm, melody: seg.melody || 'generated', seed, fps });
    const bed = tileBed(music, total);
    mixNarration(bed, clips, { bedGain: 0.26, duckGain: 0.09 });
    fs.writeFileSync(audio, encodeWav(bed.L, bed.R));
    const names = { colors: 'Colors', shapes: 'Shapes', numbers: 'Counting 1–10', animals: 'Animal sounds', firstWords: 'First words' };
    return { video, audio, seconds: total, label: seg.label || names[seg.lesson] || seg.lesson, scene: 'flashcards', seed, bpm, music: music.melody, items: items.length, narrated: narrate, ageBand: scene.ageBand };
  }
}
