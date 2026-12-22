<!-- maintained in this repo; update through the RSI loop after each review -->
# Ad QA Checklist

> The standard every ad cut gets checked against before it goes to Mariano or the client. Built from ~520 of Mariano's Frame.io notes (Sep–Oct 2026) across Nuvé, DermaQ, Sovely, Modern Hearing, EYEMOS, Rescue Roofing, Rippl and Brand Collective, plus Milan's own QA rules.
>
> **Rule:** every item that reaches Mariano costs a revision round. He's angriest about repeats ("I'm not going to write this 20 times", "this is part of your QA", "PAY ATTENTION TO WHAT WE GENERATE").



---

## How a QA review runs

1. **Find the ad.** Brand + number → the `<brand> creatives` Notion DB. Match it against BOTH `Concept No.` and `AD`. Pull the script, the reference, and the Notion page comments (client rules live there, e.g. the Nuvé "Silk 3 Pro" trademark ban).
2. **Get the cut** from Frame.io: the newest version in the version stack.
3. **Revision round?** First give a fixed / not fixed verdict on every comment from the previous version.
4. **Run this checklist**, then the brand's cheat sheet. Facts precedence is script, then reference, then brand bible or website.
5. **Post every verified finding** as its own timestamped Frame.io comment. Use `HH:MM:SS:FF` for 30fps and drop-frame `HH:MM:SS;FF` for 29.97. One issue, one fix, zero dashes. Register each posted comment, including follow ups, in the learning loop.

### Don't flag
- Hook variants stacked in the review cut. That's intentional; they get split at final export.
- An AI creator or green-screen layer that moves corners to keep the key visual visible.
- Reference elements the script doesn't include.
- Anything you can't verify by eye or ear. Never post "missing caption" from text-scanner (OCR) output alone, and never post "no SFX" based on a comparison with the previous version. Check the current version on its own.
- Forced B-roll on a slow talking head concept, or artificial speedups for a 60+ audience, when the concept style is meant to stay slower.
- Tiny passing AI artifacts below 1x noticeability, tiny component details, subtle character likeness nitpicks, and B-roll that literally matches the script line.
- Minor single word caption capitalization, tiny rephrasings, or missing hyphens when the story flows.
- Tiny incidental background labels and small corner security cam overlays.

---

## The checklist (★★★ = he flags it constantly)

### 1. SFX ★★★ (#1 complaint)
- [ ] Device ON = SFX, every time, for the full length of the clip: roller hum, suction, light-on click, lens flare.
- [ ] Every animation, pop-up, text slam or big red X has an SFX. An X takes a *negative* sound.
- [ ] No random SFX: no clicks where nothing happens, no SFX on smooth transitions.
- [ ] Use the brand's established SFX ("the right sucking sfx we used before").

### 2. Product accuracy ★★★
- [ ] It's OUR device: right shape and size (not "too fat"), right logo, no garbled brand name.
- [ ] **Nuvé:** never show the plastic cap or lid; show it on, with dust or powder flying. Never "Silk 3 Pro" in VO, captions or visuals (trademark).
- [ ] The product doesn't appear before the script reveals it. Showing the device or packaging early makes it feel like an ad.
- [ ] Show the right product when each one is named (creams, stones, files…).
- [ ] **Sovely / any detergent:** every bottle or package carries a label. Use made-up brands, never real ones.
- [ ] Our own packaging matches the real colours and layout exactly.

### 3. AI realism ★★★
- [ ] No hallucinated text, numbers, calendars or checkboxes.
- [ ] Nothing physically impossible: a washing machine with no door, a file on top of the foot, a device morphing into a phone, a lid that can't open.
- [ ] Scale is realistic (no tiny person next to a giant leg).
- [ ] Prefer real footage or the brand's own clips over AI. "We are overusing AI when real clips would be better."
- [ ] Every AI clip checked frame by frame before it goes in.
- [ ] No digital zoom in effects.
- [ ] Directional continuity holds across cuts: phone ear, facing and walking direction, object or vehicle approach. Compare background landmarks across hook and replay or POV versions so mirrored clips are caught. Flag every repeated occurrence.
- [ ] Hands handle the product naturally. Two hands when the action needs two. No stiff or lingering hands after a drop.
- [ ] Props look modern and relatable.
- [ ] Readable close up packaging logos are real brand text, not garbled AI letters.

### 4. Captions and text ★★★
- [ ] **Question mark on every question.** Punctuation follows the Notion script exactly.
- [ ] Words and spelling match the VO and script. Post concrete script or VO wording mismatches and unscripted added lines even when the picture seems to fit the changed word.
- [ ] Center aligned, in one fixed position for the whole video.
- [ ] Never covering the main subject (heels, device, face, the reveal).
- [ ] Long captions split into 2 blocks, each sentence in its own caption.
- [ ] Native caption font is Proxima Nova Semibold unless the brand guidelines specify otherwise. Flag custom or oversized captions. Not overly bold, no Title Case On Every Word. Comment bubbles look native.
- [ ] Headline: white background, black text, the key word in a colour (often red). Visible from frame 1 and kept the whole video when the reference does.
- [ ] Text contrasts with the clip (no white on white).
- [ ] Captions in sync with the audio.

### 5. Safe zone and framing ★★
- [ ] The key area (heels, device, face) is inside the safe zone. Otherwise zoom about 30% and reposition, or replace the clip.
- [ ] The AI character or green-screen layer doesn't cover the main area.
- [ ] No green-screen spill on edges.
- [ ] Selfie clips with backwards text are mirrored.

### 6. Hooks and retention ★★★
- [ ] The first frame stops the scroll on its own: a product demo, a fast multi-cut, a crazy visual (fire, hammer, explosion), or a green-screen headline.
- [ ] The hook text is fully visible from frame 1, so viewers instantly know the topic.
- [ ] Judge pacing and B-roll against the concept's intended style. A fast montage still wants frequent clip changes. A slow talking head does not need forced B-roll.
- [ ] Clips aren't cut before a motion finishes, and stills aren't held too long.
- [ ] If pacing drags for that concept, point to the dead gap or boring clip. Do not ask a 60+ audience brand for an artificial speedup.

### 7. Clip selection ★★
- [ ] No clip used twice in the same video. On a duplicate, name both timestamps and ask for a different angle.
- [ ] Every clip matches what the VO says (no "random clip").
- [ ] Weak clips get replaced with a better shot, not patched with a caption box.
- [ ] No blurry, glitchy or 1-frame clips.
- [ ] Talent is consistent: same speaker (skin tone, hair), the right age band (e.g. DermaQ 30s–40s), one fixed angle, no camera movement in stationary talking clips.
- [ ] Before/after: several examples that clearly look like different days, no "Before"/"After" text, not the identical angle.
- [ ] Dead space in a frame is filled with relevant overlays or B-roll.
- [ ] Transitions only when the location changes. Keep it native.

### 8. Voice and audio ★★
- [ ] AI VO keeps the same voice quality the whole way, isn't robotic, has energy, no odd gaps, no doubled words. Flag synthetic sounding VO early and ask for a realistic voice.
- [ ] Pronunciation is right (watch brand and science words: bloodstream, lives, waste, degrading, Nuvé "noo-vay").
- [ ] Music sits in the background (usually −5 dB under VO), fits the mood (drama, suspense, lo-fi), isn't stock-sounding, and never drops out partway.
- [ ] Add a song if the video has none.
- [ ] Loudness around −14 LUFS, true peak no higher than −1 dB. Flag anything clipping or far too quiet.

### 9. Reference and Notion ★★
- [ ] Caption style, text size, headline placement and visual style match the reference.
- [ ] Every extra hook, version, split-test or no-B-roll export requested in Notion or Slack is delivered.
- [ ] Script line deletions applied exactly (Mariano often cuts disclaimers and "Tap below" lines).

---

## Brand quick-flags
- **Nuvé:** device with no cap, powder flying, roller SFX on every running shot, no "Silk 3 Pro", premium white look only when the script asks for it.
- **DermaQ:** device suction SFX, legs are the winning angle, avatar in her 30s–40s, no weight-loss or medical claims, before/after without labels.
- **Sovely:** labeled (fake-brand) detergent everywhere, question marks, crazy scroll-stopper hooks, headline kept the whole video.
- **Modern Hearing:** consistent AI voice, delete the disclaimer lines Mariano cuts, our hearing aid only after the brand is mentioned, transitions only on a location change.
- **EYEMOS:** packaging matches the real box exactly, change clips every 2–3 seconds, "60-day money-back guarantee".

*Source data: Frame.io crawl 2026-11-04 (Sep comments by file crawl; Oct via audit log). Some Sep comments on Sovely/EYEMOS have no author attached, so the real count is higher.*
