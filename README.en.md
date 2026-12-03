# Lucky Lottery

> **Draws at a glance · Forecasts with reasons · Numbers that are yours** — an offline Chinese lottery companion.

Covers the major China Welfare Lottery and China Sports Lottery games as a **single-file HTML + Android WebView** app. Open it in a browser, or build it into an APK for your phone.

![version](https://img.shields.io/badge/version-v1.9-c0392b)
![platform](https://img.shields.io/badge/platform-Android%20WebView-3ddc84)
![single file](https://img.shields.io/badge/single--file-HTML-d4a017)
![license](https://img.shields.io/badge/license-MIT-blue)

<p align="center">Language: <a href="README.md">简体中文</a> · <a href="README.zh-TW.md">繁體中文</a> · <strong>English</strong></p>

---

## Screenshots

<p align="center">
  <img src="docs/screenshots/01-home.png" width="235" alt="Draw board and next-draw forecast" />
  <img src="docs/screenshots/02-forecast.png" width="235" alt="Expert read and suggested numbers" />
  <img src="docs/screenshots/03-footer.png" width="235" alt="Mini games and version info" />
</p>

<p align="center"><sub>390 × 844 viewport</sub></p>

---

## What it is

Lottery players do two things all the time: **check the draws**, and **pick a set of numbers that feels like their own**.

Lucky Lottery puts both in one app. It sells no tickets and predicts nothing — it lays the draw information out clearly, then turns the numbers already around you — birthday, phone number, barcode, the time and place of this moment — into a slip.

| Game | Operator | Play | Draw data | Forecast | Number generation |
|------|----------|------|:---------:|:--------:|:-----------------:|
| Double Color Ball | Welfare Lottery | 6 red (1–33) + 1 blue (1–16) | ✓ | ✓ | ✓ |
| Super Lotto | Sports Lottery | 5 front (1–35) + 2 back (1–12) | ✓ | ✓ | ✓ |
| Seven Happy | Welfare Lottery | 7 red (1–30) | ✓ | ✓ | ✓ |
| Permutation 3 | Sports Lottery | 3 digits (0–9) | ✓ | ✓ | ✓ |
| Welfare 3D | Welfare Lottery | 3 digits (0–9) | ✓ | ✓ | ✓ |
| Permutation 5 | Sports Lottery | 5 digits (0–9) | ✓ | — | — |
| Happy 8 | Welfare Lottery | 20 numbers (1–80) | ✓ | — | — |

The draw hall covers every game above; "Today's numbers" defaults to Double Color Ball and can be changed freely.

## Three core scenarios

**① The draw is out and you want the result now.**
The latest draw is on screen the moment you open the app — red balls, blue balls, three-zone split, odd/even ratio, all at a glance. Past draws stay reachable, and any draw can be locked in as your kept numbers with one tap.

**② You want to know whether this draw has anything to say.**
A six-factor statistical model offers four expert judgments, then a set of suggested numbers. Every score can be broken down — how much comes from heat, omission, and trend — so nothing is a black box. The same issue always yields the same result; it never changes on a tap.

**③ You want a set of numbers that is truly yours.**
Fifteen mini games turn birthdays, phone numbers, lucky colors, and barcodes, plus the time, place, and feel of the moment, into digits — all feeding the same number pool. Your numbers finally have a story instead of being a cold string of random digits.

## Highlights

- **All draws on one screen** — the latest draw on open, past draws reachable, one-tap lock-in.
- **A forecast that explains itself** — every score breaks down; one issue, one result.
- **Fifteen mini games** — shake, rock-paper-scissors, dice, fortune sticks, blind boxes… turning everyday numbers into your slip.
- **One shared number pool** — every source feeds the same pool, weighted by popularity.
- **Kept numbers and matching** — photograph a ticket or enter it by hand and compare.
- **Single file, zero dependencies, offline** — one HTML is the whole app; build it into an APK too.

> ⚠️ **For entertainment only**: this project offers no ticket purchasing, no betting, and makes no prediction guarantees. It is not betting advice.

---

## Modules

The app is built from five main modules, plus a first-run setup screen and a standalone draw hall.

| Module | Description |
|--------|-------------|
| **01 Draw board** | Aggregates official lottery draw data; the latest draw is on screen at once, with update status and manual refresh. Falls back to the most recent cache when the desktop browser has no native proxy. |
| **02 Next-draw forecast** | A multi-factor statistical model produces four expert judgments, a set of suggested numbers, and four supporting datasets (hot numbers, omissions, trends, traditional references). Suggestions can be added to the number pool in one tap. |
| **03 Today's numbers** | Five lottery types (Double Color Ball, Super Lotto, Permutation 3, Welfare 3D, Seven Happy) with free add/remove. Generation is weighted by number-pool popularity; per-ball locking, whole-set locking, group add/remove, and a full reshuffle are supported. |
| **04 Match & kept numbers** | Photograph a ticket or enter kept numbers by hand and compare them against today's numbers. Kept tickets can also be locked directly from the draw hall. |
| **05 Mini games** | Fifteen mini games, all feeding into the same number pool (see "Mini games" below). |
| **Setup screen** | Collects "life numbers" on first run — birthday, lucky color, phone number, barcode — as the initial source for the pool. |
| **Draw hall** | A standalone page for browsing past draws; any draw can be locked as kept numbers. |

---

## The forecast model: how the math works

The forecast is neither random drawing nor a neural network — it is a **deterministic multi-factor weighted scoring model**.

### Input

A lottery type's historical draw sequence (red and blue balls counted separately), plus structural features of the previous draw such as odd/even split and three-zone distribution.

### Six factors and weights

Each candidate red ball gets a total score `S(n)`:

```
S(n) = 0.32·heat + 0.22·omission + 0.18·trend + 0.12·zone + 0.08·tradition + 0.08·balance + 0.02·seed
```

| Factor | Weight | How it is computed |
|--------|--------|--------------------|
| Heat | 32% | How often the number has appeared, divided by the highest count |
| Omission catch-up | 22% | Periods since its last appearance, capped at 6 then normalized |
| Recent trend | 18% | Share of the last 3 draws in which it appeared |
| Zone rotation | 12% | The hottest zone in the previous draw is down-weighted to 0.4; others stay at 1.0 |
| Traditional resonance | 8% | Whether the number's last digit falls in the zodiac / five-elements / hexagram / constellation mapping |
| Odd-even balance | 8% | Numbers that run against the previous draw's odd/even lean get a boost |
| Stability seed | 2% | A deterministic perturbation hashed from the issue number and history, breaking exact ties |

### Building the combination

1. Rank candidates by `S(n)` descending.
2. Greedily pick numbers under a sum constraint: after adding each number, skip it if `|current sum − target| > 18 + remaining slots × median number`, where `target` is the historical average sum. This avoids extreme all-high or all-low combinations.
3. Blue balls (or back-zone numbers) are ranked separately by frequency plus seed perturbation, and the top N are taken.

### Determinism

- The model contains no `Math.random()`. All "randomness" comes from an FNV-1a hash plus a linear congruential generator (LCG), seeded by `lottery type | issue number | date | history string`.
- Results are cached under the same signature and computed once per issue.
- Switching lottery type, changing pages, tapping adopt, or refreshing never changes the result; only a new issue number triggers a new calculation.

### Where the four expert judgments come from

The overall / distribution / structure / cold-number conclusions are derived directly from the historical data (for example, whether the three zones are balanced, whether odd/even is skewed, whether the longest omission is abnormal) — not from a copy template.

---

## How other prediction models compare

Lottery draws are **independent random events** — each draw is unaffected by the previous one. Given that, prediction approaches differ mainly in interpretability and reproducibility:

| Model | Approach | Strengths | Limits |
|-------|----------|-----------|--------|
| Pure random | Uniform random draw | Simple to implement | Uses no historical information |
| Single-factor hot/cold | Chase only hot numbers, or only cold ones | Intuitive | One factor; easily swings to the other extreme |
| Neural networks (LSTM / CNN / Transformer) | Fit "patterns" in the historical sequence | Strong expressiveness | Lotteries have no memory, so they overfit noise; need training data and compute; hard to interpret |
| Regression / time series | Fit trends and cycles | Statistically rigorous | An independent random sequence has no trend to fit |
| Reduction filtering | Build a large base set, then filter by conditions | Interpretable, reproducible, reduces bet count | Only reduces the number of bets; does not change per-bet odds |
| **This project: multi-factor weighting + constrained greedy** | Score with several interpretable factors, then form groups under a sum constraint | Deterministic, interpretable, offline, reproducible | Still a number-selection strategy; does not improve odds |

This approach was chosen because it explains *why* these numbers were picked (every score can be broken down) and because one issue always yields one result — users never see a different set on every tap.

> For reference: the Double Color Ball jackpot odds are 1 in 17,721,088; Welfare 3D straight-play odds are 1 in 1,000. No model changes those numbers.

---

## Mini games

All fifteen games feed numbers into the same pool, tagged with their source (for example "Wooden fish (Double Color Ball)" or "Three elements (time + place + people)"). Some games award coins, which can be wagered in rock-paper-scissors.

**🍀 Lucky number** — Collects every "life number" you entered under My Profile: birthday, lucky color, phone number, barcode, and so on. Each category can be toggled individually, and weighted entries count ×3. This is the source closest to "your own numbers".

**🗺️ Three elements** — Breaks the present moment into time, place, and people: time is the current hour/minute/second, place is your geolocation (or a manual entry), people is the current headcount — all split into digits for the pool.

**📱 Shake** — Tap the phone icon or enable the motion sensor. Shake intensity accumulates into numbers, and at certain thresholds you also meet a historical draw number, which joins the intensity digits in the pool.

**📷 Snap a number** — Take or pick a photo; OCR extracts the digits in the image and moves them into the pool.

**🎫 Kept numbers** — Photograph a ticket, or enter 6 red + 1 blue by hand. Kept tickets are listed, can be selected into the pool, and can be locked from the draw hall.

**✊ Rock-paper-scissors** — Best of three, with optional coin wagering. Win / draw / loss map to high / mid / low digit ranges, and the number of wins decides the pool digits.

**⏱️ Precision tap** — Timing starts on tap; press the target at exactly 1.000 seconds. The closer you are, the better the reward; the pressed time goes into the pool.

**🎰 Fortune wheel** — Thirty-three numbers printed on the wheel. Tap the center to spin, tap "Stop" to freeze it; whatever the pointer lands on enters the pool.

**🧧 Red packet rain** — Tap falling red packets for five seconds. The amount you grab is credited as coins, and the amount goes into the pool.

**🔮 Fortune stick** — Tap the tube to draw a stick, which returns a stick level and verse along with lucky digits for the pool.

**🎲 Roll the dice** — Roll three dice and take the three face values plus their sum as candidate digits to select from.

**🎁 Blind box** — Nine boxes. Open them one by one, then tap a prize box to send its digits into the pool; prizes also go into your inventory.

**🐟 Wooden fish** — Tap as much as you like with no time limit. Each tap generates a fresh recommended set from a fixed seed (pick a lottery type), so the numbers update steadily as you tap.

**🎯 Whack-a-mole** — Five rounds of reaction testing; hit the target as soon as it appears. The average reaction time in milliseconds goes into the pool.

**📦 Scan a barcode** — Point the camera at a product barcode (manual entry and random are also available); the barcode digits enter the pool.

---

## Getting started

### In a browser

Open `lucky-numbers.html` directly. No build, no server, no network required.

```bash
python -m http.server 8233   # or serve it statically so a phone on the same network can open it
```

### Build the APK

```bash
python android-app/build.py          # output: android-app/dist/幸运彩票-<version>.apk
python android-app/build.py --clean
```

Fully offline build, no Gradle involved — the SDK's own `aapt2 → javac → d8 → zipalign → apksigner` chain does the work.

| Dependency | Requirement |
|------------|-------------|
| Python | 3.9+ (standard library only) |
| JDK | 17 or 21 |
| Android SDK | build-tools 35.0.0 + platform android-34 |

The script auto-detects your SDK / JDK. Override with `ANDROID_SDK_ROOT`, `JAVA_HOME`, and `APK_BUILD_ROOT` on another machine.

---

## Project layout

```
rich-lucky/
├── lucky-numbers.html                 # main source (single file, inline CSS + JS)
├── android-app/
│   ├── build.py                       # offline build script
│   ├── dist/                          # built APKs
│   └── app/src/main/
│       ├── assets/lucky-numbers.html  # copy used for packaging (synced by build.py)
│       ├── AndroidManifest.xml
│       ├── java/com/lucky/app/MainActivity.java
│       └── res/mipmap-*/
└── docs/screenshots/                  # screenshots above
```

---

## How it works

- **Single-file HTML**: inline CSS + JS, single column on mobile and two columns at ≥700px; no framework, no build, no CDN.
- **WebView shell**: intercepts official draw endpoints and injects cross-origin headers; permissions use the platform APIs; `minSdk 24 / targetSdk 34`.
- **Persistence**: `localStorage` with legacy-state migration and structural guards.
- **Number model**: a local multi-factor statistical model with no random source, so results are reproducible.
- **Design**: festive Chinese red (deep-red gradient, warm white cards, gold trim) with no blur or glow, so it runs on older WebView builds.

---

## Changelog

| Version | code | Notes |
|---------|------|-------|
| **v1.9** | 10 | Six field-tested fixes (multi-color balls for Happy 8, single-row kept-number layout, generation only fills new sets, suggested numbers merged into the pool, pool shown as a plain list, group state sync); version number added to the footer. Latest APK: `android-app/dist/幸运彩票-1.9.apk` |
| v1.8 | 9 | UI rearrangement: festive red system, compact draw board, unified 32px balls, forecast card with the expert read first |
| v1.7 | 8 | Full UI rebuild: solid background, fine grid, numbered section skeleton |
| v1.6 | 7 | Visual rebuild: no blur, solid hard-edged panels |
| v1.5 | 6 | Information-architecture rearrangement: draw results become the hero card, six forecast sections added |
| v1.4 | 5 | Bug hunt and UX polish (state machines, visible pool updates, locked numbers in the signature) |
| v1.3 | 4 | Profile data feeds the number pool; daily cache deep-copy with signature |
| v1.2 | 3 | Today's numbers once a day; generation weighted by real popularity |
| v1.1 | 2 | Custom lottery types, phone layout, graceful draw-API fallback, offline APK build |
| v1.0 | 1 | First working version |

---

## Disclaimer

This is a personal entertainment tool for generating numbers. It is not affiliated with any lottery operator, offers no ticket purchasing, does not predict draw outcomes, and is not investment or betting advice. All "forecast / analysis / suggested numbers" are statistical demonstrations over historical data; lottery draws are independent random events, and no model can improve your odds.

Please play responsibly and within your means. Not for minors.

---

## License

[MIT](LICENSE) © 2026 ScienceBuddha
