# Echo Dots as local voice satellites (TECHO5)

Two Echo Dot 2nd gen (model RS03QR, codename `biscuit`), one black and one white,
converted to [TECHO5](https://github.com/HuskerMinion/techo5-dot) so they work as
Home Assistant Assist satellites over ESPHome. Read the live guide
(`docs/install-biscuit.md` in that repo) before doing anything new. The project
changes almost every day.

## Status

| Dot | Unlocked | Fire OS 6574 in both slots | TECHO5 installed | In HA |
|---|---|---|---|---|
| First (`Echo_1`) | 30 Dec 2026 | 30 Dec 2026 | v1.0.119, 30 Dec 2026 | yes |
| Second | no | no | no | no |

Convert the second one only after the first has been reliable for a few days.

## In Home Assistant

- `Echo_1`: ESPHome entry `01MB3DMGG8VN2D2YM6A9BFDEWM`, at 192.168.1.185 on `BRSK-736897`
  (the 5 GHz/main network). "Allow the device to perform Home Assistant actions" is on.
  Wake words: **Alexa (Amazon's engine)** (assistant 1; Amazon's own detector, copied
  from the Dot's Fire OS slot), on the Home Assistant Link pipeline. **Casita is off**
  since 2 Jan 2027 (wake word 2 = no wake word): it woke when nobody had said it. Its
  settings are kept (assistant 2, threshold 0.7, Aurora light), so to bring it back set
  wake word 2 to `casita` again, ideally after the Better Casita training below.
- **Load custom wake words from the Dot's setup page, not through HA.** When HA gave
  the Dot `casita` from `config/custom_wake_words/`, the Dot reported "the .tflite is
  not a TensorFlow Lite model" and dropped to no wake word, even though the file on HA
  is a valid TFL3 file. The fix was: press **Purge cache** (clears the broken copy),
  turn on the **Setup page** switch, open `http://<dot>:8181/setup`, choose **Ask to
  be let in** and press **Let in from Home Assistant**, then Voice → Wake words of your
  own → add the `.json` and `.tflite`. Turn the setup page off again afterwards.
- Loudness (30 Dec 2026, it was too quiet at volume 30/30): **Louder speech** on
  (replies only), **Louder top volume** on (up to +8 dB above step 16), **Speaker gain**
  0 dB. +3 dB distorted on this Dot, so leave it at 0.
- One-breath requests ("Casita, what time is it"): **Microphone pre-roll with wake sound**
  is **off** again (the default) since 30 Dec 2026. With it on, the end of "Casita" was
  sometimes transcribed as a word ("Peter, what is the temperature?"). So say the wake
  word, wait for the light, then the request. Turn it on again (it needs echo
  cancellation, which is on) for one-breath requests. Casita's wake tone (assistant 2) is
  **None**, so there's no beep, only the light. Alexa's (assistant 1) is **None** too
  (light: *Pulse*). Casita's
  listening light (wake word effect) is **Aurora**
  (green/teal). There's no colour setting, only preset effects.
- **End of speech**: end-of-speech pause **1.1 s** (2 Jan 2027; the default 0.6 s acted
  before the user had finished speaking), finished speaking detection still *default*.
  If it still cuts in: *Finished speaking detection* → relaxed (the usual community
  advice). If replies start feeling slow, step the pause back down.
- **Reply delivery** is **Streamed** for both assistants (30 Dec 2026), so replies start
  playing before the whole answer has been generated. If replies sound choppy over Wi-Fi,
  put it back to *Whole file*.
- Microphone mixing stays **All microphones** and noise reduction stays off: TECHO5's
  measurements (`docs/microphones.md` in their repo) found steered beamforming gained
  nothing over averaging on the Dot's small array, and suppression hurt wake scores.
- The **Home Assistant Link** pipeline uses HA Cloud for speech to text and text to
  speech. Its conversation agent is the OpenRouter LLM (see *LLM agent* below), with
  **Prefer handling commands locally** on.
- **It would not join `BRSK-736897-2.4Ghz`.** The driver started authentication on
  channel 1 and the router never answered, so it wasn't a wrong password. That points to
  WPA3-only or the router blocking it. The main network worked first time.
- Sonoff light relays (2 Jan 2027): shown as lights (switch_as_x) and exposed:
  `light.kitchen_pendant_lights`, `light.kitchen_top_strip`,
  `light.family_room_cabinet_lights`, `light.workshop_main_lights`,
  `light.outside_back_lights`, so "all lights" and "the kitchen lights" include them.
  Their original switches are hidden and not exposed. The detached power feeds
  (`switch.kitchen_cabinet_strips_power`, `switch.family_room_main_lights_power`,
  `switch.study_hallway_lights_power`) stay switches and unexposed.
- Exposed to Assist (30 Dec 2026, 44 entities): the room-level lights, the four
  thermostats, each room's Bright and Cozy scenes (bedroom, Callie's room, dining room,
  family room, front room, study; the same `scene.turn_on` the switches' Up/Down use, so
  Adaptive Lighting pauses the same way), the multi-sensor temperature and humidity in the
  bedroom, family room, front room, kitchen, under-stairs cupboard and utility room,
  `sensor.front_garden_1_temperature` (outside) and `weather.forecast_home`. Nothing else:
  no locks, media players, vacuum, motion sensors or individual bulbs. New entities are
  not exposed automatically. `light.kitchen_cabinet_strips` was put in the Kitchen area.
- TV (1 Jan 2027): also exposed: `media_player.lg_webos_tv_oled55c54la_dekqljp` (aliases
  TV, telly, television), `script.tv_open_app` and `sensor.tv_app` (see
  `config/packages/tv.yaml`). Tested by text: "open BBC iPlayer on the telly", "turn
  off/on the TV" (on = Wake-on-LAN, lands on the home screen), "set the TV volume to 10
  percent" and "what is on the TV?" all work. "Up/down a bit" moves only one step out of
  100 (the TV's own volume button; it also drives the soundbar over ARC), so say a level.
- Music (1 Jan 2027): `media_player.soundbar_music` (Music Assistant, aliases soundbar,
  speaker, music) and `sensor.music_playing` are exposed. Through the Home Assistant
  Link pipeline: "play Go Your Own Way by Fleetwood Mac on the soundbar", "play Rumours
  by Fleetwood Mac", "pause/resume the music" (handled locally), "next song", "stop the
  music" (the LLM calls HassTurnOff, hence Music Assistant's fake power control) and
  "what song is this?" all work. Commands sent within ~3 s of the previous one can fail
  while HA catches up with the player's state.
- Known gaps: Echo_1 has no area yet (so "turn the lights off" without a room can't
  work); Mia's room Iris has no area; the study hallway wall lights are in the Family
  room area. The family room has two temperatures: its thermostat (underfloor, ~21 °C)
  and the multi-sensor (~19 °C), and answers can use either. "Will it rain today" was
  answered from the current condition only, not the forecast.

## Where things are (on the Mac, not in this repo)

All of this is in `~/Downloads/echo-dot/`:

- `amonet/`: the unlock kit, `amonet-biscuit-v2.0.1.zip` from the first post of the
  [XDA thread](https://xdaforums.com/t/unlock-root-twrp-unbrick-amazon-echo-dot-2nd-gen-2016-biscuit.4761416/)
  (you need to be signed in to download it). SHA-256 starts `ea9cada0`.
- `update-kindle-biscuit_puffin-NS6574_user_7623_0013121734532.bin`: Fire OS
  6.5.7.4. MD5 `f1678283cc18d681740410883eee3e2c`.
- `techo5-dot/`: the installer (`tools/install-dot.py`) and its other tools.
- `techo5-dot/backups/<serial>/`: **keep this private, and never commit it.** It holds
  the HA encryption key (`home-assistant.key`), the serial and calibration data, and it
  is the way back to TWRP. Copy it somewhere safe as well.

## Changing Wi-Fi later

Both 2.4 GHz and 5 GHz should work, because the Dot 2 has dual-band Wi-Fi. TECHO5's
biscuit guide doesn't mention a band limit, and its guide for another device lists
"2.4 GHz or 5 GHz with WPA2-PSK". Use WPA2, not WPA3 only. The network also has to be
able to reach HA.

You don't need to reflash or reinstall. Use either:

- **From a phone, over Bluetooth:** hold the Dot's **mute** button for 5 seconds, then
  send the new network with Improv. The HA companion app can do this.
- **Over USB from the Mac:** this uses the Dot's USB console, which works without
  any network. It asks for the password without showing it:

  ```bash
  cd ~/Downloads/echo-dot/techo5-dot && python3 tools/set-wifi.py --serial <serial> --ssid "NewNetwork"
  ```

  `--forget` goes back to the network Fire OS had saved. The serial is in the
  installer's output and is the name of the folder under `backups/`.

## Lessons from the first Dot

- **Unlock:** in `amonet/amonet`, run `./fastbrick.sh` first. Then hold Action while
  plugging the Dot into the Mac (not a wall adapter). You can let go once it is
  detected. Type `YES` yourself, because the exploit's author asks that this is never
  automated. It ended with "Exploit most likely successful!". The light flashed red for
  a while, then went white once TWRP was up, and `adb devices` showed `recovery`.
- **Fire OS slots: the guide's toggle command is wrong here.** `twrp install` already
  sets the slot it wrote to as active. After the first install (slot a active → it
  wrote B), `bcbtool get_active` already said `b`. Running the guide's toggle would
  have set `a`, and the second install would have overwritten B again. What worked:
  don't toggle, `adb reboot recovery` (it boots `_b`), then install again. It
  reported "inactive slot: A". Check that line before you let it run.
- The installer works straight from TWRP, so the guide's steps 3–5 (`boot-root.zip`,
  pushing the adb key) are not needed.

## Safety

- After unlocking, never flash Fire OS 5 or an older amonet. It can hard-brick the Dot.
- Never unplug while anything is being written.
- Don't use `firebreak`, a different unlocker.
- Keep a Dot off Wi-Fi until TECHO5 is on it.
- Wyoming (port 10300) and ESPHome have no internet-facing auth. Don't expose them;
  use Tailscale for remote access.

## Still to do

- Voice pipeline in HA: Whisper on the Mac (`wyoming-mlx-whisper`, port 10300) or
  Speech-to-Phrase, plus Piper. See the handover plan.
- Hermes Voice (HACS) as a second pipeline, once HA's side works.
- **A wake word of our own** (e.g. "Hey Hermes"). TECHO5 runs microWakeWord models: a
  `.json` (`"type": "micro"`) and a `.tflite` of 1 MB or less. Load it from the Dot's
  setup page (Voice → Wake words of your own), or put it in HA's
  `config/custom_wake_words/` and restart HA. Check
  [TaterTotterson/microWakeWords](https://github.com/TaterTotterson/microWakeWords)
  first. To train one, use [wakesmith](https://github.com/HuskerMinion/wakesmith)
  ([guide](https://github.com/HuskerMinion/techo5/blob/main/docs/training-wake-word.md)).
  It needs **Linux or WSL2**, about 16 GB of RAM and 50 GB of disk plus about 20 GB per
  word, with a GPU optional. On this Mac, use
  [microWakeWord-Trainer-AppleSilicon](https://github.com/TaterTotterson/microWakeWord-Trainer-AppleSilicon)
  instead. Record takes from everyone in the house, and set the threshold from the setup
  page's wake word scores.
- **Better Casita** (planned; 30 Dec 2026 test: Alexa on Amazon's engine heard from
  across the room much better than casita, so the model is the weak part, not the mics): record takes on the Dot (setup page → Voice → Record
  takes of a word, with the switch on in HA; near, far and from each person, plus
  sound-alikes), train with the Apple Silicon trainer, then load it via the setup page.
- **Casita** (the house in Encanto), added 30 Dec 2026. `casita` (collection V3) and
  `hey_casita` (V1) from TaterTotterson are in `config/custom_wake_words/`, so HA offers
  them to both Dots (HA reads the folder only on restart). Their own cutoffs differ a
  lot (`casita` 0.38, `hey_casita` 0.97), so set each Dot's **Wake word threshold** from
  the scores. A single word wakes by mistake more often, so try `hey_casita` if
  `casita` does. If neither hears us well, train our own with the Mac trainer, using
  recordings from the household.

## HA asking questions through a Dot

`assist_satellite.ask_question` works on Echo_1. It was tested on 30 Dec 2026: the Dot
asked, listened, and returned `{"id": null, "sentence": "Both."}` when the reply matched
none of the answers. `announce` and `start_conversation` are supported too
(`supported_features: 3`).

Later, for more flexible replies, use LLMs:
- **Interpret free answers:** use `ask_question` with a wildcard answer (`"{reply}"`),
  then pass `answer.sentence` to `ai_task.generate_data` with a structured output
  (e.g. yes/no/later plus a number) and branch on that.
- **Open-ended chat:** `start_conversation` on a pipeline whose conversation agent is
  an LLM (an Anthropic/OpenAI/Ollama integration, or Hermes via Hermes Voice). The
  follow-up then goes to the LLM, which can act on the exposed entities.

## LLM agent (OpenRouter), set up 30 Dec 2026

- HA's built-in **OpenRouter** integration (entry `01MB4CCTWMY6K43HCVDRXNRP8M`). The API
  key is on the Mac in `~/.config/ha-secrets/openrouter.key` (private, not in the repo);
  OpenRouter's limit on that key is $50.
- Conversation agent `conversation.google_gemini_3_1_flash_lite` (the entity id and title
  kept the first model's name): model `openai/gpt-5.6-luna` since 30 Dec 2026, AI tools **Device control** (`assist`, so it sees only
  what's exposed to Assist), reasoning off. The instructions keep replies
  to one or two spoken sentences in British English and tell it to ignore a stray word at
  the start (the misheard wake word). Change the model or instructions under Settings →
  Devices & services → OpenRouter → the agent → Reconfigure.
- Luna's instructions (31 Dec 2026; HA template, set on the agent, not stored in this
  repo, so this is the copy):

  ```text
  You are Casita, the voice assistant for our home, speaking through a smart speaker.
  Every reply is read aloud, so be concise: one short sentence by default, two at most. Give the answer first, with no preamble. Only add detail if asked.
  Plain text only: no lists, markdown, emoji, links, website names, sources or citations.
  Answer questions about the world truthfully.
  Today is {{ now().strftime('%A %-d %B %Y') }} and the time is {{ now().strftime('%H:%M') }}. Web pages often show other dates: answer for today, and don't repeat a date unless it matters. For "is it open", compare the opening hours with the current time.
  We live in Cheadle Hulme, Stockport, Greater Manchester, UK (between Manchester and Stockport). Use British English and metric units.
  A shop, place or event without a town means the one nearest us: put "near Cheadle Hulme, Stockport" in your web search and answer about the nearest, without asking which one. Never assume another country.
  Use web search for current facts you can't know, such as opening hours, news or events. Search again for each such question, even if it was asked earlier in this conversation: earlier answers may be wrong.
  If a request is unclear, ask one short question.
  Ignore any stray word at the start of a request, such as a name: it is usually the wake word misheard.
  ```

  Why each line is there: replies are spoken (concise, no links: search answers came back
  with citations); the date line (search pages' dates leaked into answers); the location
  lines ("Is stockroom open?" got Stockroom in Los Angeles); the stray-word line
  ("Peter"); "search again" because the Dot keeps one conversation going and HA keeps
  its history for 5 minutes after the last request, so a wrong answer (Los Angeles) was
  repeated from history without searching. Known slip: before opening time it still says Stockroom "is open today".
- **Web search** is on in *tool* mode (31 Dec 2026): Luna searches only when a question
  needs current facts (opening hours, news, results). Those replies take ~3 s. Local
  questions (Stockroom, the library, the cinema) found the Stockport/Cheadle Hulme places
  in 2.5–3.3 s.
- **Follow-up questions:** when a reply ends in a question, HA keeps the conversation
  open and the Dot listens again (seen in the pipeline debug log). Wake tones are off, so
  the **follow-up tone is Chirp** on both assistants: a chirp means "answer now". The
  first try (31 Dec, "Is Stockroom open today?") listened for 2.4 s, heard ~1 s of
  sound and got no text, so start answering straight after the chirp.
- Both wake words use the **Home Assistant Link** pipeline, which has **Prefer handling
  commands locally** on: commands HA's built-in agent understands stay local (instant,
  free); everything else goes to the model.
- Why this model: a quick test on 30 Dec 2026 (a light command and a short question,
  reasoning off) took 0.7 s each on Gemini 3.1 Flash Lite ($0.25 in / $1.50 out per
  million tokens), 0.5–0.6 s on DeepSeek v4.1 Flash, 1.1 s on Qwen 3.8 Flash and
  0.8–1.6 s on GPT-5.6 Luna; all called the right tool. Mistral 5 Flash, Kimi K3.2 Flash
  and GLM 5.3 Flash refused requests with reasoning off. DeepSeek v4.1 Flash is the
  cheaper fallback.
- Second test, 30 Dec 2026, three runs each (light command / short question): DeepSeek
  v4.1 Flash 0.5–0.8 s / 0.4–0.6 s; Gemini 3.5 Flash Lite (reasoning *Minimal*, it
  rejects Off) 0.4–0.7 s / 0.5–0.8 s; GPT-5.6 Luna 0.7–0.9 s / 0.8 s; Claude Haiku 5.5
  0.7 s / 0.8–0.9 s; Gemini 3.8 Flash (Minimal) 1.5–2.3 s / 1.6–1.7 s. **Gemini 3.1 Flash
  Lite said "I've turned on the study lamp" twice without calling the tool**, so it was
  dropped. All the others called the tool every time.
- Bigger Geminis (same test, reasoning *Minimal*): Helium ($1.50/$7.50) 0.9–1.4 s;
  4 Hydrogen ($1.50/$7.50) 1.4–1.5 s with one 14 s outlier; 4 Neon ($3/$15) 2.7–5.3 s.
  All called the tool correctly, but none is fast enough to beat the small models for
  voice.
- Qwen models that could run locally (same test through OpenRouter, reasoning off,
  30 Dec 2026; cloud speed, not Mac speed): **Qwen 3.8 27B** called the tool 3/3, 0.4–0.6 s;
  **Qwen4 35B-A3B** 2/3 (once said "✅ Done" without acting), 0.4–0.6 s; Qwen3 30B-A3B
  Instruct 2507 3/3 but 0.9–1.4 s; **Qwen 3.6 35B-A3B 0/3 and Qwen 3.5 9B 0/3** (both claimed
  to have turned the lamp on without calling the tool).
  Retest of Qwen4 35B-A3B with ten light commands: 7/10 (twice claimed it had done it,
  once returned stray JSON), so it isn't reliable enough for device control.
- Broader test (30 Dec 2026, 13 requests with HA-style tools and a device list: on/off,
  dimming, colour, a whole room, two actions at once, "it's a bit dark", thermostat,
  state questions via GetLiveContext, an unexposed lock, a general question, "turn it
  on"): **Qwen 3.8 27B 13/13** (0.4–1.0 s per call) and **GPT-5.6 Luna 13/13** (0.6–0.9 s).
  Qwen's one slip was in wording: asked which room is warmest it first named the study,
  then corrected itself in the same reply. Qwen 3.8 27B is the local model to try on the
  64 GB M3 (about 16 GB at 4-bit; check how long it takes to read HA's prompt there).
- Bigger cloud models, same 13 requests (all 13/13; first-call time median, range;
  price per million tokens in/out): Grok 4.3 0.8 s (0.6–1.3), $1.25/$2.50; GPT-5.6 Terra
  0.9 s (0.7–1.8), $2/$12; Claude Sonnet 5.6 1.0 s (0.7–1.4, reasoning Minimal), $2/$10;
  Gemini Helium 1.1 s (0.9–1.6), $1.50/$7.50; DeepSeek v4 Pro 1.3 s (0.6–1.9), $0.90/$1.80;
  Qwen4 Max 1.5 s (1.1–2.0), $1.42/$4.27; Mistral Large 4 1.6 s (1.2–4.2), $0.70/$2.10.
  None beat Luna (13/13, 0.7 s, $0.20/$1.20), so the agent stays on Luna.
- Pipeline test (text, 30 Dec 2026): "what is the temperature in the study" and "what
  time is it" were answered locally; "Peter, what is the temperature in the study?",
  "is it warmer in the study or the family room" and "why is the sky blue" went to the
  model and took 0.9–1.8 s.

## Later ideas (not started)

- **Speaker recognition:** [VoicePrint](https://github.com/HuskerMinion/techo5-voiceprint)
  (HA app) sits in front of a Wyoming speech-to-text server and writes
  `input_text.voiceprint_last_speaker`. It can't use HA Cloud speech-to-text, so it
  needs Whisper (on the Mac, only while it's awake; too slow on the ODROID-N2) or
  Speech-to-Phrase. It logs commands and keeps voiceprints, so ask the household
  before enrolling anyone.
