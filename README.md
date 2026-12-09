<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <img src="assets/hero-light.svg" width="100%" alt="I find out how things work by taking them apart. Viswes Vijayaragavan Sivakumar. A model-kit runner holds his projects as numbered parts.">
</picture>
</p>

I'm Viswes, a junior in Computer Science Engineering. I build systems end to end, run them, and write down what broke. I would rather have a running thing with three known problems than a correct plan with none.

This page is laid out like the instruction sheet of a model kit. Each project is a numbered part. A solid part is built, a dashed outline is not built yet, and the numbers were measured, not estimated.

<br>

<img src="assets/runner-a.svg" width="100%" alt="Runner A: Things I run">

<img src="assets/tab-a1.svg" height="26" alt="A1, in service"><br>
**[The homelab](https://tringytrongy.tech)**<br>
Sixteen containers on a second-hand office PC, with three separate ways in from outside and a build log that records what I got wrong. ZFS runs on the host and everything else lives in a container, never on the host.<br>
`HP EliteDesk 800 G3` `Proxmox VE 9` `4 × 4 TB in RAIDZ1` `2.31 Gbit/s on the 2.5GbE link`

<img src="assets/tab-a2.svg" height="26" alt="A2, works"><br>
**[rusp](https://github.com/TringyTrongy/rusp)**<br>
End-to-end encrypted file transfer between your own devices, written in Rust: a CLI, a terminal UI, and a desktop and Android app. A short code feeds a SPAKE2 key exchange, every frame is sealed with ChaCha20-Poly1305, and the relay in the middle only ever sees ciphertext.<br>
`v0.2.0` `Rust, Tauri 2, Leptos` `40–70 MB/s over a direct Wi-Fi link`

<img src="assets/tab-a3.svg" height="26" alt="A3, works"><br>
**[Gmail to Thunderbird Archiver](https://github.com/TringyTrongy/gmail-to-thunderbird-archiver)**<br>
Tick emails in Gmail, click once, and exact copies land in a local Thunderbird archive. The inbox and the Google storage quota stay clean, and nothing leaves the PC.<br>
`v3.2.2` `browser extension, Thunderbird add-on, native helper`

<img src="assets/tab-a4.svg" height="26" alt="A4, works"><br>
**[Sago](https://github.com/TringyTrongy/argus)**<br>
An offline voice assistant for Android. Speech recognition, the language model and the voice all run on the phone, and a lamp shows whenever it reaches for the web. A depth camera on the USB-C port adds measured distances for someone who cannot see the room.<br>
`Kotlin` `Gemma on LiteRT-LM` `sherpa-onnx`

<br>

<img src="assets/runner-b.svg" width="100%" alt="Runner B: Things you can open right now">

Three simulations that run in a browser tab. No install, no sign-up, no dependencies.

<img src="assets/tab-b1.svg" height="26" alt="B1, works"><br>
**[Tropism](https://tringytrongy.github.io/tropism/)** · [source](https://github.com/TringyTrongy/tropism)<br>
Particle life as a living research figure. Drag one number in a table and watch a different kind of creature assemble.<br>
`188 tests` `4–5 ms a step at 5,000 particles`

<img src="assets/tab-b2.svg" height="26" alt="B2, works"><br>
**[Drift](https://tringytrongy.github.io/drift/)** · [source](https://github.com/TringyTrongy/drift)<br>
Ionic wind from the field up: a fan with no moving parts, solved live in the browser and plotted against Townsend's law with no fitted constants. The README has a table of where the model and the simulation disagree.<br>
`Poisson on a 240 × 120 grid` `two Web Workers`

<img src="assets/tab-b3.svg" height="26" alt="B3, works"><br>
**[Ebru](https://tringytrongy.github.io/ebru/)** · [source](https://github.com/TringyTrongy/ebru)<br>
A digital paper-marbling tray. Float ink, rake it, stir it into spirals, then pull a print into a book of numbered specimens.<br>
`vector ink, closed-form marbling maths` `SVG and 3600 × 2400 PNG export`

<br>

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/measured-dark.svg">
  <img src="assets/measured-light.svg" width="100%" alt="Measured, not estimated. 16 containers on one second-hand office PC. 2.31 Gbit/s across the direct 2.5GbE link. 40 to 70 MB/s for rusp over a direct Wi-Fi link. 13.5 ms median ONNX inference on a PC CPU.">
</picture>
</p>

<br>

<img src="assets/runner-c.svg" width="100%" alt="Runner C: Things that sense">

Models and microcontrollers, mostly from a semester of industry projects at Forge.

<img src="assets/tab-c1.svg" height="26" alt="C1, in progress"><br>
**Service-call intelligence**<br>
My module in a ProtoSem team project: it listens to service-centre calls in five languages and says what the complaint is. It is a team project and the source is private.

<img src="assets/tab-c2.svg" height="26" alt="C2, works"><br>
**[Vizion](https://github.com/TringyTrongy/vizion)**<br>
Resistor and capacitor detection on a Raspberry Pi 5 with a USB webcam. The model runs on the Pi's own CPU.<br>
`YOLO26n exported to NCNN` `2,197 training images`

<img src="assets/tab-c3.svg" height="26" alt="C3, in progress"><br>
**[Edge AI C7](https://github.com/TringyTrongy/edge-ai-c7)**<br>
A YOLO detector for two parts I designed in Fusion 360, trained on rendered images, with ONNX export, an accuracy check after export and a CPU benchmark. Not yet on a device, and the README says so.<br>
`mAP50 0.956 on 80 held-out images` `13.5 ms median on a PC CPU`

<img src="assets/tab-c4.svg" height="26" alt="C4, works"><br>
**[One ESP32 rig, five tasks](https://tringytrongy.github.io/protosem-iot/)** · [source](https://github.com/TringyTrongy/protosem-iot)<br>
A single ESP32 rig that grows from a local web server into a logged, automated, cloud-connected light.<br>
`ESP32` `MQTT` `Firebase`

<img src="assets/tab-c5.svg" height="26" alt="C5, works"><br>
**[Krishi Mitra](https://github.com/TringyTrongy/krishi-mitra)**<br>
A conversational assistant that helps Indian farmers find government schemes, check eligibility and apply, in ten languages.

<br>

<img src="assets/runner-d.svg" width="100%" alt="Runner D: Research and making">

<img src="assets/tab-d1.svg" height="26" alt="D1, in research"><br>
**GAUNTLET**<br>
A gold trading strategy for MetaTrader 5, built under a protocol I wrote to make it fail early instead of looking good in a backtest. Eight gates, a written economic reason before any code, and no martingale sizing or averaging down.

<img src="assets/tab-d4.svg" height="26" alt="D4, works"><br>
**Laser-cut enclosure**<br>
A finger-jointed six-panel box, drawn by a Python script instead of by hand.<br>
`80 × 100 × 140 mm`

<br>

<img src="assets/runner-x.svg" width="100%" alt="Not built yet">

<img src="assets/tab-a1x.svg" height="26" alt="A1, not built yet"><br>
**Backups for the homelab**<br>
A proper 3-2-1 strategy does not exist yet. This is the biggest gap and I know it.

<img src="assets/tab-d6.svg" height="26" alt="D6, designed in CAD"><br>
**Sequential shifter**<br>
For my sim-racing rig, designed in Autodesk Fusion. Pull back to shift up, push forward to shift down. It exists in CAD only.

<img src="assets/tab-d3.svg" height="26" alt="D3, idea, not launched"><br>
**3D Gaussian splatting for property**<br>
A capture service for buildings still under construction, for buyers who cannot fly in to see them. An idea, not launched.

<br>

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/TringyTrongy/TringyTrongy/metrics/github-dark.svg">
  <img src="https://raw.githubusercontent.com/TringyTrongy/TringyTrongy/metrics/github-light.svg" width="100%" alt="On GitHub, counted daily. A graph of my contributions in the last year, week by week, and a strip showing what they are: commits, pull requests, reviews, issues, new repositories and work in private repositories.">
</picture>
</p>

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/TringyTrongy/TringyTrongy/metrics/github-commits-dark.svg">
  <img src="https://raw.githubusercontent.com/TringyTrongy/TringyTrongy/metrics/github-commits-light.svg" width="100%" alt="Commits to my own public repositories in the last year: which repositories they went to, and the weekday and hour they were made.">
</picture>
</p>

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/TringyTrongy/TringyTrongy/metrics/github-reach-dark.svg">
  <img src="https://raw.githubusercontent.com/TringyTrongy/TringyTrongy/metrics/github-reach-light.svg" width="100%" alt="Every pull request I have opened, drawn as one part each: merged, open, or closed without merging. Beside it, my stars and public repositories climbing over time.">
</picture>
</p>

### Tools, with receipts

No percentages. Nobody knows 90% of Python.

| Tool | Where it was used |
| :-- | :-- |
| Rust | rusp: the protocol core, the CLI, the terminal UI and the Tauri 2 app, with its interface compiled from Rust to WASM |
| Kotlin, C++ | Sago: a Jetpack Compose app with a native depth-camera module |
| JavaScript | Tropism, Drift and Ebru, with no dependencies, and the Gmail archiver |
| TypeScript, Next.js | [tringytrongy.tech](https://tringytrongy.tech) |
| Python | Vizion and Edge AI C7: datasets, training, export and benchmarks |
| C++ on ESP32 | The five-task IoT rig: MQTT, Firebase, a relay and two sensors |
| Proxmox VE, ZFS, LXC, Docker | The homelab |
| Fusion 360, Shapr3D | The detector parts, the shifter and a mechanical design intake at iQube |
| MQL5 | GAUNTLET |

### Off the sheet

- **ProtoSem at Forge, KCT Tech Park.** Innovation Engineer for the fifth semester: twenty weeks of industry projects instead of lectures and exams.
- **Nova Team Challenge, iQube, KCT.** First place in 2024 and again in 2025.
- **Discover Denmark, June 2026.** Ten days at Aarhus University and the University of Southern Denmark on the green transition.
- **Upstream.** Pull requests to [AnyPS5](https://github.com/boykopovar/AnyPS5/pulls?q=is%3Apr+author%3ATringyTrongy). The graph above shows which are merged and which are still in review.
- **Formula 1 and sim racing.** Race weekends are non-negotiable. The shifter above is for the rig.
- **Away from the desk.** Badminton, and photographs on [Pexels](https://www.pexels.com/@tringytrongy/).

<br>

<a href="https://tringytrongy.tech"><img src="assets/contact.svg" width="100%" alt="The rest of the kit is at tringytrongy.tech"></a>

<p align="center">
  <a href="https://tringytrongy.tech">tringytrongy.tech</a> ·
  <a href="https://www.linkedin.com/in/viswesvijay/">LinkedIn</a> ·
  <a href="https://www.pexels.com/@tringytrongy/">Pexels</a>
</p>
