// The browser side of the voice agent. ~150 lines, no framework.
// 1) ask our server for a token  2) join the LiveKit room  3) publish the mic
// 4) play the agent's audio  5) show live transcripts + latency sent by the agent
const { Room, RoomEvent, Track } = LivekitClient;

const $ = (id) => document.getElementById(id);
let room = null;
let micOn = true;
const segments = new Map(); // transcript segment id -> DOM node

function setState(label, cls = "") {
  $("state").textContent = label;
  $("state").className = "pill " + cls;
  const orb = $("orb");
  orb.classList.toggle("thinking", label === "thinking");
  orb.classList.toggle("idle", label === "offline");
}

async function start() {
  $("start").disabled = true;
  $("hint").textContent = "Connecting...";
  try {
    lockSwitches(true);
    const res = await fetch("/token?" + switchQuery());
    if (!res.ok) throw new Error("token server error " + res.status);
    const { url, token } = await res.json();

    room = new Room({ adaptiveStream: true, dynacast: true });
    wire(room);
    await room.connect(url, token);
    await room.localParticipant.setMicrophoneEnabled(true);

    setState("waiting for agent", "think");
    $("hint").textContent = "Waiting for the agent to join... (is `uv run src/agent.py dev` running?)";
    $("mute").disabled = false;
    $("stop").disabled = false;
  } catch (err) {
    console.error(err);
    $("hint").textContent = explain(err);
    $("start").disabled = false;
    setState("offline");
    lockSwitches(false);
  }
}

function explain(err) {
  const m = String(err && err.message ? err.message : err);
  if (m.includes("Permission") || m.includes("NotAllowed"))
    return "Microphone blocked. Click the lock icon in the address bar and allow the mic.";
  if (m.includes("token server")) return "The token server failed. Check the terminal running src/server.py.";
  return "Could not reach LiveKit (" + m + "). Is the LiveKit server running and LIVEKIT_URL right in .env?";
}

function wire(room) {
  room.on(RoomEvent.TrackSubscribed, (track) => {
    if (track.kind !== Track.Kind.Audio) return;
    const el = track.attach();
    document.body.appendChild(el);
    animateOrb(track.mediaStreamTrack);
  });

  room.on(RoomEvent.ParticipantConnected, (p) => {
    if (p.isAgent) {
      $("hint").textContent = "Agent joined. Say hello!";
      setState("listening", "live");
    }
  });

  // The agent publishes its state ("listening", "thinking", "speaking") as an attribute.
  room.on(RoomEvent.ParticipantAttributesChanged, (changed, p) => {
    const s = changed["lk.agent.state"];
    if (!s) return;
    setState(s, s === "thinking" ? "think" : s === "speaking" ? "speak" : "live");
  });

  // Live captions: both your words (from STT) and the agent's words arrive on this topic.
  room.registerTextStreamHandler("lk.transcription", async (reader, info) => {
    const attrs = reader.info.attributes || {};
    const id = attrs["lk.segment_id"] || reader.info.id;
    const isUser = info.identity === room.localParticipant.identity;
    let text = "";
    for await (const chunk of reader) {
      text = isUser ? chunk : text + chunk; // user segments resend full text; agent streams deltas
      showSegment(id, isUser, text, attrs["lk.transcription_final"] !== "true");
    }
    showSegment(id, isUser, text, false);
  });

  // Our agent sends one latency row per turn on the "latency" data topic (see src/latency.py).
  room.on(RoomEvent.DataReceived, (payload, _p, _k, topic) => {
    if (topic !== "latency") return;
    addLatency(JSON.parse(new TextDecoder().decode(payload)));
  });

  room.on(RoomEvent.Disconnected, () => {
    setState("offline");
    $("start").disabled = false;
    $("mute").disabled = true;
    $("stop").disabled = true;
    $("hint").textContent = "Call ended. Click start to talk again.";
    lockSwitches(false);
  });
}

function showSegment(id, isUser, text, interim) {
  if (!text.trim()) return;
  const box = $("transcript");
  box.querySelector(".empty")?.remove();
  let node = segments.get(id);
  if (!node) {
    node = document.createElement("div");
    node.className = "msg " + (isUser ? "user" : "agent");
    node.innerHTML = `<b>${isUser ? "You" : "Agent"}</b><span></span>`;
    box.appendChild(node);
    segments.set(id, node);
  }
  node.querySelector("span").textContent = text;
  node.classList.toggle("interim", interim);
  box.scrollTop = box.scrollHeight;
}

function addLatency(r) {
  const box = $("latency");
  box.querySelector(".empty")?.remove();
  $("mode").textContent = r.mode;
  const total = r.total ?? (r.end_of_turn || 0) + (r.llm_ttft || 0) + (r.tts_ttfb || 0);
  const scale = Math.max(4, total) ; // seconds that fill the bar
  const pct = (v) => `${Math.max(0, ((v || 0) / scale) * 100)}%`;
  const cls = total < 1 ? "good" : total < 2 ? "ok" : "bad";
  const row = document.createElement("div");
  row.className = "row";
  row.title = `end of turn ${r.end_of_turn ?? "-"}s, LLM ${r.llm_ttft ?? "-"}s, TTS ${r.tts_ttfb ?? "-"}s`;
  row.innerHTML = `<span>turn ${r.turn}</span>
    <div class="bar"><span class="c-eot" style="width:${pct(r.end_of_turn)}"></span>
    <span class="c-llm" style="width:${pct(r.llm_ttft)}"></span>
    <span class="c-tts" style="width:${pct(r.tts_ttfb)}"></span></div>
    <span class="total ${cls}">${total.toFixed(2)}s</span>`;
  box.prepend(row);
}

function animateOrb(mediaTrack) {
  const ctx = new AudioContext();
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 256;
  ctx.createMediaStreamSource(new MediaStream([mediaTrack])).connect(analyser);
  const data = new Uint8Array(analyser.frequencyBinCount);
  const orb = $("orb");
  (function tick() {
    analyser.getByteFrequencyData(data);
    const level = data.reduce((a, b) => a + b, 0) / data.length / 255;
    orb.style.transform = `scale(${1 + level * 0.6})`;
    if (room) requestAnimationFrame(tick);
  })();
}

$("start").onclick = start;
$("stop").onclick = async () => { await room?.disconnect(); room = null; };
$("mute").onclick = async () => {
  micOn = !micOn;
  await room.localParticipant.setMicrophoneEnabled(micOn);
  $("mute").textContent = micOn ? "Mute" : "Unmute";
};

// ---- Switches: the same knobs as .env, but for one conversation (no restart needed) -------
const boxes = () => document.querySelectorAll("#switches input[type=checkbox]");

function switchQuery() {
  const q = new URLSearchParams();
  boxes().forEach((b) => q.set(b.dataset.k, b.checked ? "1" : "0"));
  const p = document.querySelector("#switches input[name=persona]:checked");
  if (p) q.set("persona", p.value);
  return q.toString();
}

function showSwitches(s) {
  boxes().forEach((b) => (b.checked = !!s[b.dataset.k]));
  document.querySelectorAll("#switches input[name=persona]").forEach((r) => (r.checked = r.value === s.persona));
}

function lockSwitches(on) {
  $("switches").classList.toggle("locked", on);
  $("sw-note").textContent = on ? "End the call to change switches." : "Used the next time you click Start talking.";
}

async function loadDefaults() {
  try {
    showSwitches(await (await fetch("/settings")).json());
  } catch (err) {
    console.warn("could not read .env defaults", err);
  }
}

$("sw-reset").onclick = loadDefaults;
loadDefaults();
