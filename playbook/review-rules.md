<!-- maintained in this repo; update through the RSI loop after each review -->
# Review rules

## 2b. THE STANDARD: 10/10, boil the ocean (Milan, 2026-11-10, said it 4x — never make him ask again)
Apoge's bar is "video perfect". The FIRST report must be the complete one. Milan should never need to say "check hallucinations / clip selection / audio / quality" afterwards. Before reporting, do ALL of this:
1. Read EVERY `clips_*.png` (every clip, first/mid/last frame) AND every `sheet_*.png`. Write a one-line verdict per clip against its VO line. No sampling.
2. Run the numeric passes: per-clip brightness + sharpness + orange cast (mean gray, Laplacian variance, (R-B)/lum), `ears.py` (voices + SFX, see section 2c), VO-gap music level, device-SFX hi-band ratio (4–9k vs 0.1–4k on device-running clips vs no-device clips), loudness.
3. Reuse check **per export**: hook N + its body + the shared CTA are one ad. Compare the CTA's clips against every hook and body (same person/set/pose = reuse), and within each body.
4. Product model consistency: same device design in every shot (band width, colour, roller colour, head shape). A different-looking unit = flag.
5. Visual contradicts the line (smooth feet on "you'll never get smooth heels", massage on "scrubbing harder") = flag.
6. Every on-screen label/graphic: covers the product or result? quote style consistent (curly vs straight)? cluttered over a store page?
7. Grade per clip: orange/washed-out/murky clips vs the brand's "true-to-life" rule.
8. First frame of every hook AND the last frame of the ad: sharp, on-message, product + URL at the end.
9. Notion: page body + inline comments + page comments + client rules in the vault checklist (e.g. Nuvé "Silk 3 Pro" trademark rule vs the script; if they conflict, ask Milan, don't post).
10. Revision round: fixed / partly fixed / not fixed for every old comment, verified on the new frames.
11. Motion + continuity pass: read `work/motion.txt` (per clip: mot / sharp / bri / zoom|res|mag + exposure flags). mag <~0.8 on a non-talking clip = frozen AI still or zoom-only Ken Burns, so flag it with every timestamp. `ZOOM-IN?` is a digital zoom candidate on any clip. Also check: set/room jumps within one scene, wardrobe changes, a character appearing in the wrong role before being introduced, the "after" lit warmer/glowier than the "before", unblended product on payoff shots, reused shots across the body (not just within hooks), CGI physics (objects fusing), line-vs-visual on problem lines (show the actual problem, e.g. cakey foundation, not bare skin), dark/orange CTA grade, last frame = clean end card with product + offer + link. Check 180 degree continuity with background landmarks, not just facing direction, and flag every repeated mirrored or reversed cut.
End the report with a score out of 10 and what gets it to 10.

## 2c. EARS — hear the audio (every review, before reporting)
Claude can't play audio, so `scripts/ears.py` listens for it (local models, free, ~1 min):
```
python3 scripts/ears.py work \
   --sections "hook1=0-4.4,hook2=4.5-8.3,body=19-58,cta=59-66"     # times from report.txt transcript
```
- Demucs splits VO from music+SFX. Then: **AST (AudioSet)** tags the music+SFX stem per second, plus a `hi xN` whir index
  (device/roller/suction shots should read >=1.5x the ad median; ~0.2x on a device-running shot = no device SFX → flag).
- **Voices:** ECAPA voiceprints cluster every VO segment into speakers (A, B…; `?` = short segment, low confidence) and
  audeering wav2vec2 estimates **age + gender** per segment. The SECTION VOICE MATRIX is the verdict for "is hook X the
  narrator?": same voice ~0.65+, different ~<0.45. Age is ±10y; use it for gross mismatches (40y voice on a 70y face).
- ⚠️ NEVER judge "same/different voice" from pitch alone. Pitch said MH 379 hooks 1+3 were a different voice; voiceprints proved
  they were the narrator (0.74 vs body). That wrong comment cost a correction (2026-11-11).
- **Per-character voice consistency across ALL exports** (Milan, 2026-11-11): build a matrix of each character's lines across every hook file + body + CTA (ECAPA, ~0.65+ = same). A character whose voice changes between hooks/body/CTA = flag. Also check each voice's age vs the character's stated/visible age.
- **Voice must sound real for the environment** (Milan, 2026-11-11): an airport hall, street, car, bathroom each sound different. Check (a) the music+SFX stem for room ambience (AST: crowd, PA, traffic, footsteps; a bed that is only music = no ambience), and (b) VO dryness (decay after word ends ~<200ms = studio-dry). Dry studio VO in a big public space, or no location ambience = flag with the exact ambience/reverb to add.
- **Voice fidelity + mix vs ref** (Milan, Glowmirelle 25, 2026-11-17: "voice quality sounds good, not like cheap quality voice"). On the 44.1k demucs stems (separate the ref the same way) use `scripts/vq.py` (`load`, `stats`): (a) per-character average spectrum vs 300-3k. A cliff at ~12 kHz = 24 kHz TTS export (cheap, muffled), so flag a character band-limited while others aren't (GM25: Claire cut at 12k, Evelyn/James 16k). (b) per-scene 20 dB word-decay + per-line level: same ~60 ms and ±0.3 dB in bathroom/cafe/dinner = no space. (c) bed vs ref: median no_vocals dB + silent seconds (GM25 −27 dB wall-to-wall vs ref −39 dB with 17 s silence = music too hot, needs dropouts).
- **Long AI dramas (5+ min, e.g. GM25 2026-11-17, Milan asked for 3 extra passes):** on pass 1 also list every clip <0.5 s from clips.json (flash cuts), check mirror/compact physics (is she actually looking into it?), set + table geography across a scene, wardrobe/hair within one moment, inserts shot in a different location (marble vs cafe table), offer flatlay vs every item the VO names, and the longest static holds on key lines.
- Still not covered (needs a real listener): robotic/flat delivery, mispronounced names, awkward breaths. Whisper low-confidence
  words are the hint; say "verify by ear" in chat, don't post.

## 3. The brutal pass — check ALL of these, every time

Read `report.txt`, then look at **every** `clips_*.png`, `sheet_*.png`, and `ref_*.png` (and zoom with frames.py on anything suspicious).

**A. Clip selection (clip by clip, against the VO line it sits under)**
- Does the visual literally show what the VO says at that moment? ("random clip" = fail). E.g. "wearing these" must show the device worn; "not covering it with another cream" should show cream; "after the first week, puffiness eases" must show visible progress.
- Reference beat match: put cut vs ref side by side (same beat order). Where the ref has a graphic (price slam, guarantee badge, X icons, volume bar, labeled chip, sold-out tag, collage), the cut needs it too.
- No clip reused twice (same shot/angle at two timestamps). Name both timestamps and ask for a different angle.
- No digital zoom in effects.
- Talent: right age band for the brand (Modern Hearing 65+, DermaQ 30s–40s), the SAME presenter/character throughout (face, hair, outfit, accessories), no random different spokesperson.
- Product: OUR product in every shot, same shape/colour/logo every time; not shown before the script reveals it.
- Before/after: visible progression per stage, believable, brand claims respected.
- Pacing: judge against the concept's intended style. Flag a dead gap or boring clip when the concept is meant to move. Do not force B-roll onto a slow talking head, and do not ask a 60+ audience brand for an artificial speedup. Do not post measurement based pacing notes.

**A2. Quality bar (Milan: "each clip selection should be top notch", 2026-11-10) — do this in the FIRST pass**
- Rank clips by brightness + sharpness (mean gray + Laplacian variance at mid-frame); flag murky/underexposed clips (mean < ~45/255) and soft/blurry ones.
- First frame of every hook must be clean, sharp, well-framed (no motion-blurred grab, no cropped face).
- Same person for "I" lines within a hook; note if a first-person body swaps faces every shot.
- Lines with no visual payoff: credibility lines (specs, "FDA registered", prices) need a callout/badge; reaction lines ("Isn't it crazy?") need a reaction or the thing being reacted to; random filler shots (case held to the sky, porch lounging) get flagged.

**B. AI hallucinations (zoom in)**
- Hands/fingers, limbs, faces, teeth; mirror reflections (pose/direction must match physically); scale; objects morphing mid-clip (device changing shape when it rotates, TV image swapping); garbled text on screens/signs/packaging/calendars; impossible physics; character design drifting (hair, headband, outfit) between scenes.
- Hands must handle the product naturally. Flag one handed actions that need two, and stiff or lingering hands after a drop. Flag dated props.
- Readable close up packaging logos with garbled AI brand text. Ignore tiny incidental background labels and small corner security cam overlays.
- Skip tiny passing AI artifacts below 1x noticeability, over reading tiny component details, and subtle character likeness nitpicks.
- Blurry/smeared/glitchy frames, 1-frame flashes.
- Floating objects: product held with no hand touching it, or hovering/semi-transparent above a palm (MH 379 0:07, 0:25). Props that aren't what the VO names ("ear tips" shown as pearl beads). Read EVERY clips_*.png before the first report — Milan asked for a second pass on DermaQ 80 and MH 379 because the first one skipped them (2026-11-10).
- Deepfake / age-swap: every body part must be swapped, not just the face (pointing hands in selfies, arms). Check skin texture stays consistent frame to frame (age spots popping in/out). Voice must match the new face: run ears.py — estimated voice age far below the face (MH 543: ~44y voice on a 70+ face) or a voiceprint matching the raw source = voice untouched → flag (MH 543, 2026-11-10). If an aged face still reads as a young person with wrinkles + grey hair (tight jaw, full cheeks, thick hairline, smooth neck), call for a redo from a REAL older reference face, not patch fixes.
- Claims via visuals (e.g. DermaQ "fat melting/goo dripping" = fat-loss implication).

**C. Grammar & captions (verify every hit on the frame — OCR is only a hint)**
- Words match the VO exactly (missing/extra words: "used" vs "used to", "were" vs "are").
- Punctuation follows the Notion script exactly: commas, periods, **question marks on every question**, quotes on quoted speech ("what?", "Dad, ...").
- Capitalization: sentence starts capitalised, mid-sentence words not; brand names exact (DermaQ, Modern Hearing, Knowles).
- Kinetic/word-by-word captions: OCR is useless here, so read the FIRST word of every sentence and hook on the 2fps sheets for capitalization ("no more", "don't go", "women are") and check mid-sentence words aren't capitalised ("You can"). Also check within-version clip reuse (same woman/set a few seconds later). Missed on DermaQ 80 first pass (2026-11-10).
- Caption breaks don't glue two clauses ("with stopped").
- Word spacing: if OCR glues words on MANY captions ("mywife", "bythe", "afriend", "it'sa"), zoom in. It's usually real tight tracking on the caption style, not OCR noise. Flag as one global comment (DermaQ 82, 2026-11-09).
- Style/size/position vs reference; readable for the audience (65+ → bigger); never covers face/device/result; contrast.
- Default native caption font is Proxima Nova Semibold unless the brand guidelines specify otherwise. Flag custom or oversized captions.
- Skip minor single word capitalization nitpicks, especially on lines already being changed or removed.
- Headline present from frame 1 if the ref has one.

**D. Voiceover & audio**
- VO vs script diff in report: missing/repeated/changed lines (testimonials: real audio may differ slightly — don't flag natural filler). Post concrete wording mismatches and unscripted added lines even when the visual seems to fit the changed word. Do not nitpick tiny rephrasings when the story flows. Facts precedence is script, then reference, then brand bible or website.
- Robotic or synthetic sounding delivery, voice changing quality, odd gaps, doubled words, mispronounced brand/product names (verify by ear; whisper mishears names). Flag AI sounding VO early.
- Music under VO, not dropping out; SFX on device/pop-ups — only claim missing SFX if confirmed by ear/spectrogram on the CURRENT version.
- Loudness: report it in chat ONLY. ⚠️ Milan deleted loudness comments on Vitaly (2026-11-06) and MH 379 (2026-11-10) even after saying "sure" — don't offer to post it.

**E. Instructions**
- Every Notion instruction done (extra hooks/versions, deletions, "replicate the ref", "from scratch"), every earlier Frame.io comment addressed (on revisions).

## 3b. Milan's own calls (learned from his edits on MH 379, 2026-11-10) — apply to every brand
He ADDED (so always check):
- Never show OUR product being thrown in a bin/trash, damaged, or treated as junk — even if the script says "junk"/"scam". Show the doubt another way.
- No cheap-looking packaging (loose plastic baggies, flimsy wrap) — it signals cheap product.
- Delivery / unboxing / doorstep shots must look like how the product really ships (Google the real delivery); AI parcels that look fake = flag.
- Product DESIGN must match ours exactly in comparison shots too (e.g. hearing aid without the ear piece / different shape = flag). Don't praise a comparison clip without checking the unit is ours.
- Voice brief "different voice, older person" = it must sound clearly older AND clearly unlike the body narrator to a listener, not just measure different. A narrator-adjacent line (e.g. hook 4's 2nd line) = same voice as the body.
Clip-selection misses caught only on a 2nd pass (DermaQ 84, 2026-11-11), check on pass 1:
- Visual shows the OPPOSITE of the line ("instead of covering up" over maxi dresses; "cover up in long pants" over sheer pants).
- Selfie clips: read the PRODUCT LABEL too, not just signs (mirrored "Dermeb").
- Creator/set reuse within one export (same woman + same room at two timestamps), not just identical shots.
- Lingerie / topless / underwear close-ups = Meta risk + influencer vibe on beauty brands.
- Longest static clip sitting on the ad's best emotional line = cut in matching B-roll, unless the concept is a slow talking head that is meant to stay on the speaker.
- Weak clips such as a plain website screenshot get replaced with a better shot. Do not patch them with a dark box behind captions.
Anatomy / mechanism accuracy (Milan, MH 567, 2026-11-15): any anatomy or mechanism visual must be medically right for the brand's condition. Hearing: canal -> eardrum -> 3 middle-ear bones -> cochlea (deep, level with the canal) -> hair cells -> auditory nerve inward -> hearing centre at the side of the brain. Age-related loss is in the cochlea (not eardrum/middle ear); high pitches are lost first at the cochlea BASE; damaged hair cells look bent/missing, not red. Sound enters via the canal, never the cheek; no waves leaving the face. Never show lost hearing "restored". Check every anatomy shot on pass 1. Placement pass (MH 567 v2, 2026-11-23, Milan had to ask): pull EVERY anatomy frame at full size and check per shot: (1) which way the face points; a front-view (coronal) ear diagram pasted on a side profile makes the canal run into the cheek and puts the cochlea under the cheekbone = wrong; (2) canal opens at the ear, never toward the face; (3) cochlea level with the canal, not at the lobe or behind the ear; (4) nerve goes inward to the SIDE of the brain, not up to the crown; (5) brain fills the skull from behind the forehead; (6) no sound waves leaving the head or passing through the face; (7) no leftover skinless/muscle necks on lifestyle or product shots.
He DELETED (so don't post these): loudness notes (again — chat only), "make captions 2.5–3x bigger", floating-product AI notes he didn't agree with, "add a 16-channel / FDA badge" style creative suggestions, and the pitch-based voice note. Creative add-ons beyond the brief are chat suggestions, not comments.

## 4. Never flag
- Stacked hook variants in one review file (split at export).
- AI creator / green-screen layer switching corners to keep the key visual visible.
- Reference elements the script doesn't include.
- Anything not verified by eye or ear: no "missing caption" from OCR alone, no "no SFX" from diffing versions.
- Issues already posted as a comment on this file (re-review = new findings only).
- For non-English ads: the English "editor reference" translation.
- B-roll that literally matches the script line.
- Tiny passing AI artifacts, tiny component details, and subtle character likeness nitpicks.
- Forced B-roll or artificial speedups that fight the concept style.
