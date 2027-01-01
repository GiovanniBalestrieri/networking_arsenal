// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright 2027 Giovanni Balestrieri and contributors

"use strict";

const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
// Update this hash together with the version:
// curl -s <PYODIDE_URL>pyodide.js | openssl dgst -sha384 -binary | base64
const PYODIDE_HASH = "sha384-0Tw0jFeRF+UzB1HbzjzDi5ZNMyMclQPHmYkEquv9V+lAj/rZBHxu1c35Uq28kDPo";
const LEVEL_FILES = [1, 2, 3].map((n) => `../levels/level-${n}.json`);
const textFile = (lang, n) => `../levels/${lang}/level-${n}.json`;
// The lectures sit outside game/, so a copy of game/ alone does not have them.
const LECTURE_BASE = "https://github.com/GiovanniBalestrieri/networking_arsenal/blob/main/";
const SAVE_KEY = "networking-arsenal-game";
const MAX_OUTPUT_BLOCKS = 400;
const MAP_WIDTH = 1200;
const MAP_HEIGHT = 620;

const TRANSLATIONS = {
  en: {
    pageTitle: "Networking Arsenal: the game",
    title: "NETWORKING ARSENAL",
    loading: "Loading Python and the simulated network",
    loadingSlow: "The first visit downloads several megabytes. Later visits start from the browser cache.",
    failTitle: "The game could not start",
    failCdn: "The browser could not load Python from cdn.jsdelivr.net. Check the connection or any content blocker, then try again. You can also play without a browser. Run this in a terminal, in the folder of the project:",
    failFiles: "The browser could not load the game files. They need a web server and do not work from a file:// address. Run this in a terminal, in the folder of the project:",
    failEngine: "The game engine stopped with an error. You can play in a terminal instead. Run this in the folder of the project:",
    retry: "Try again",
    levelsLabel: "Levels",
    level: (n) => `Level ${n}`,
    levelName: (n, title, passed) => `Level ${n}: ${title}${passed ? ", passed" : ""}`,
    progress: (done, total) => `${done} of ${total} missions`,
    missionCount: (level, title, n, total) => `Level ${level}: ${title} / mission ${n} of ${total}`,
    levelDone: (level, title) => `Level ${level}: ${title}`,
    allDone: "All missions done",
    congrats: (level) => `Congratulations! Level ${level} passed`,
    courseDone: "Congratulations! You passed every level",
    next: (level) => `Start level ${level}`,
    answerLabel: "Your answer",
    send: "Send",
    hint: "Hint",
    lecture: "Read the lecture",
    reset: "Reset",
    resetAsk: "Restart this level from its first mission? The network goes back to its starting state.",
    resetYes: "Restart level",
    switchAsk: (level) => `Open level ${level}? Your missions in the current level start again when you come back.`,
    switchYes: (level) => `Open level ${level}`,
    cancel: "Cancel",
    terminal: "Terminal",
    terminalHelp: "Type help for the commands. Up and Down: earlier commands. Ctrl+L: clear.",
    run: "Run",
    resumed: "Welcome back. The game continues from your last command.",
    damagedSave: "The saved game could not be read, so the game starts again.",
    crashed: (detail) => `The game engine could not run this line: ${detail}`,
    map: "Network map",
    mapHelp: "Find the addresses with commands. The map shows them once you pass the level.",
    legend: "Solid line: cable. Dotted line: Wi-Fi.",
    here: "YOU ARE HERE",
    hereLabel: "you are logged in here",
    noAddress: "no address",
    hiddenAddress: "address hidden until you pass the level",
    machine: (label, addresses) => `${label}: ${addresses}`,
    otherLanguage: "Italiano",
  },
  it: {
    pageTitle: "Networking Arsenal: il gioco",
    title: "NETWORKING ARSENAL",
    loading: "Caricamento di Python e della rete simulata",
    loadingSlow: "La prima visita scarica alcuni megabyte. Le visite successive partono dalla cache del browser.",
    failTitle: "Il gioco non è partito",
    failCdn: "Il browser non è riuscito a caricare Python da cdn.jsdelivr.net. Controlla la connessione o eventuali blocchi dei contenuti, poi riprova. Puoi anche giocare senza browser. Esegui questo comando in un terminale, nella cartella del progetto:",
    failFiles: "Il browser non è riuscito a caricare i file del gioco. Serve un server web: non funzionano da un indirizzo file://. Esegui questo comando in un terminale, nella cartella del progetto:",
    failEngine: "Il motore del gioco si è fermato per un errore. Puoi giocare in un terminale. Esegui questo comando nella cartella del progetto:",
    retry: "Riprova",
    levelsLabel: "Livelli",
    level: (n) => `Livello ${n}`,
    levelName: (n, title, passed) => `Livello ${n}: ${title}${passed ? ", superato" : ""}`,
    progress: (done, total) => `${done} missioni su ${total}`,
    missionCount: (level, title, n, total) => `Livello ${level}: ${title} / missione ${n} di ${total}`,
    levelDone: (level, title) => `Livello ${level}: ${title}`,
    allDone: "Missioni completate",
    congrats: (level) => `Complimenti! Livello ${level} superato`,
    courseDone: "Complimenti! Hai superato tutti i livelli",
    next: (level) => `Inizia il livello ${level}`,
    answerLabel: "La tua risposta",
    send: "Invia",
    hint: "Suggerimento",
    lecture: "Leggi la lezione",
    reset: "Ricomincia",
    resetAsk: "Vuoi ricominciare questo livello dalla prima missione? La rete torna allo stato iniziale.",
    resetYes: "Ricomincia il livello",
    switchAsk: (level) => `Vuoi aprire il livello ${level}? Quando torni, le missioni del livello attuale ricominciano.`,
    switchYes: (level) => `Apri il livello ${level}`,
    cancel: "Annulla",
    terminal: "Terminale",
    terminalHelp: "Scrivi help per i comandi. Su e Giù: comandi precedenti. Ctrl+L: pulisci.",
    run: "Esegui",
    resumed: "Bentornato. Il gioco riprende dal tuo ultimo comando.",
    damagedSave: "Il salvataggio non è leggibile, quindi il gioco ricomincia.",
    crashed: (detail) => `Il motore del gioco non è riuscito a eseguire questa riga: ${detail}`,
    map: "Mappa della rete",
    mapHelp: "Trova gli indirizzi con i comandi. La mappa li mostra quando superi il livello.",
    legend: "Linea continua: cavo. Linea tratteggiata: Wi-Fi.",
    here: "SEI QUI",
    hereLabel: "hai effettuato l'accesso qui",
    noAddress: "nessun indirizzo",
    hiddenAddress: "indirizzo nascosto finché non superi il livello",
    machine: (label, addresses) => `${label}: ${addresses}`,
    otherLanguage: "English",
  },
};

const LANG = pickLanguage();
const STRINGS = TRANSLATIONS[LANG];

// ?lang= wins, so a page that embeds the game can choose the language.
function pickLanguage() {
  const asked = new URLSearchParams(location.search).get("lang");
  const wanted = asked || navigator.language.slice(0, 2);
  return Object.hasOwn(TRANSLATIONS, wanted) ? wanted : "en";
}

// JSON strings cross the border between Python and JavaScript, so there are no
// proxies to destroy. view() leaves files, services and solutions out.
const BRIDGE = `
import json
from engine import Game

_game = None

def _view(output=""):
    level = _game.level
    # Addresses are the answer to several missions, so they stay hidden until the end.
    known = level["number"] in _game.status()["passed_levels"]
    hosts = [
        {
            "id": key,
            "label": host.get("label", key),
            "kind": host.get("kind", "pc"),
            "x": host.get("x", 0),
            "y": host.get("y", 0),
            "ifaces": [{"name": i.get("name", ""), "ip": i.get("ip", "") if known else ""} for i in host.get("ifaces", [])],
        }
        for key, host in level["hosts"].items()
    ]
    return json.dumps({
        "output": output or "",
        "status": _game.status(),
        "state": _game.state,
        "level": {
            "number": level["number"],
            "intro": level.get("intro", ""),
            "outro": level.get("outro", ""),
            "lecture": level.get("lecture", ""),
            "hosts": hosts,
            "known": known,
            "links": level.get("links", []),
        },
    })

def _start(levels, save, lang, texts):
    global _game
    _game = Game(json.loads(levels), save=json.loads(save) if save else None, lang=lang, texts=json.loads(texts))
    return _view()

def _turn(line):
    return _view(_game.input(line))
`;

const $ = (id) => document.getElementById(id);

let python = null;
let levelTitles = [];
let view = null;
let drawnLevel = null;
const typed = [];
let typedAt = 0;
let draft = "";

// Private mode and sandboxed frames can throw on any access to localStorage.
const storage = {
  read() {
    try { return localStorage.getItem(SAVE_KEY); } catch { return null; }
  },
  write(state) {
    try { localStorage.setItem(SAVE_KEY, JSON.stringify(state)); } catch { /* play on without a save */ }
  },
  clear() {
    try { localStorage.removeItem(SAVE_KEY); } catch { /* nothing was saved */ }
  },
};

class LoadError extends Error {
  constructor(message, detail) {
    super(detail);
    this.explanation = message;
  }
}

async function fetchText(path) {
  try {
    const response = await fetch(path, { cache: "no-cache" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return await response.text();
  } catch (error) {
    throw new LoadError(STRINGS.failFiles, `${path}: ${error.message}`);
  }
}

function loadPyodideScript() {
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = `${PYODIDE_URL}pyodide.js`;
    script.integrity = PYODIDE_HASH;
    script.crossOrigin = "anonymous";
    script.onload = resolve;
    script.onerror = () => reject(new LoadError(STRINGS.failCdn, script.src));
    document.head.append(script);
  });
}

async function startPython() {
  await loadPyodideScript();
  try {
    return await globalThis.loadPyodide({ indexURL: PYODIDE_URL });
  } catch (error) {
    throw new LoadError(STRINGS.failCdn, error.message);
  }
}

function callPython(name, ...args) {
  python.globals.set("_args", JSON.stringify(args));
  return JSON.parse(python.runPython(`${name}(*json.loads(_args))`));
}

function startGame(levels, texts) {
  const save = storage.read();
  if (save) {
    try {
      view = callPython("_start", levels, save, LANG, texts);
      return STRINGS.resumed;
    } catch {
      storage.clear();
    }
  }
  view = callPython("_start", levels, null, LANG, texts);
  return save ? STRINGS.damagedSave : "";
}

function print(text, className) {
  if (!text) return;
  const output = $("output");
  const block = document.createElement("pre");
  block.textContent = text;
  if (className) block.className = className;
  output.append(block);
  while (output.childElementCount > MAX_OUTPUT_BLOCKS) output.firstElementChild.remove();
  output.scrollTop = output.scrollHeight;
}

function send(line) {
  print(view.status.prompt + line, "typed");
  try {
    view = callPython("_turn", line);
  } catch (error) {
    print(STRINGS.crashed(lastLine(error)), "note");
    return "";
  }
  const output = view.output.replace(/\n+$/, "");
  print(output);
  storage.write(view.state);
  render();
  return output;
}

function sendFromPanel(line) {
  const panel = document.querySelector(".mission");
  const hadFocus = panel.contains(document.activeElement);
  const level = view.status.level;
  const mission = panel.dataset.mission;
  const output = send(line);
  // The introduction of a new level stays in the terminal only.
  if (output && view.status.level === level) {
    const feedback = $("feedback");
    // The rest repeats the next mission, which the panel already shows.
    feedback.textContent = output.split("\n\n")[0];
    feedback.hidden = false;
    if (panel.dataset.mission === mission) feedback.scrollIntoView({ block: "nearest" });
  }
  // The button that was pressed may be gone, which would drop keyboard focus.
  if (hadFocus && !panel.contains(document.activeElement)) $("mission-title").focus();
  if (panel.dataset.mission !== mission) panel.scrollTop = 0;
}

function lastLine(error) {
  return String(error.message).trim().split("\n").pop();
}

function render() {
  renderHeader();
  renderMission();
  if (drawnLevel !== mapKey()) renderMap();
  markCurrentMachine();
  $("prompt").textContent = view.status.prompt;
}

function renderHeader() {
  const { level, passed_levels: passed, mission } = view.status;
  for (const button of $("levels").children) {
    const number = Number(button.dataset.level);
    const isPassed = passed.includes(number);
    button.textContent = STRINGS.level(number) + (isPassed ? " ✓" : "");
    button.setAttribute("aria-label", STRINGS.levelName(number, levelTitles[number - 1], isPassed));
    button.classList.toggle("passed", isPassed);
    if (number === level) button.setAttribute("aria-current", "true");
    else button.removeAttribute("aria-current");
  }
  if (mission) {
    $("progress-text").textContent = STRINGS.progress(mission.number - 1, mission.total);
    $("progress-bar").max = mission.total;
    $("progress-bar").value = mission.number - 1;
  } else {
    $("progress-text").textContent = STRINGS.allDone;
    $("progress-bar").max = 1;
    $("progress-bar").value = 1;
  }
}

function renderMission() {
  const { level, levels, level_title: title, mission, course_complete: courseDone } = view.status;
  const key = `${level}/${mission ? mission.number : "done"}`;
  const panel = document.querySelector(".mission");
  if (panel.dataset.mission === key) return;
  panel.dataset.mission = key;
  panel.classList.toggle("complete", !mission);
  panel.scrollTop = 0;

  $("feedback").hidden = true;
  $("answer").value = "";
  $("options").replaceChildren();
  $("hint").hidden = !mission;
  $("lecture").href = LECTURE_BASE + view.level.lecture;
  $("lecture").hidden = !view.level.lecture;
  $("next").hidden = Boolean(mission) || level >= levels;

  if (!mission) {
    $("mission-count").textContent = STRINGS.levelDone(level, title);
    $("mission-title").textContent = courseDone ? STRINGS.courseDone : STRINGS.congrats(level);
    $("mission-task").textContent = view.level.outro;
    $("next").textContent = STRINGS.next(level + 1);
    $("answer-form").hidden = true;
    return;
  }
  $("mission-count").textContent = STRINGS.missionCount(level, title, mission.number, mission.total);
  $("mission-title").textContent = mission.title;
  $("mission-task").textContent = mission.task;
  const options = mission.options || [];
  options.forEach((text, index) => {
    const letter = String.fromCharCode(97 + index);
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = `${letter}) ${text}`;
    button.addEventListener("click", () => sendFromPanel(`answer ${letter}`));
    $("options").append(button);
  });
  $("answer-form").hidden = !mission.needs_answer || options.length > 0;
}

function svg(name, attributes, text) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  if (text !== undefined) element.textContent = text;
  return element;
}

// The map changes with the level, and again when passing it reveals the addresses.
function mapKey() {
  return `${view.level.number} ${view.level.known}`;
}

function renderMap() {
  const map = $("map");
  map.replaceChildren();
  drawnLevel = mapKey();
  const hosts = new Map(view.level.hosts.map((host) => [host.id, host]));
  for (const [from, to, medium] of view.level.links) {
    const a = hosts.get(from);
    const b = hosts.get(to);
    if (!a || !b) continue;
    map.append(svg("line", {
      x1: a.x, y1: a.y, x2: b.x, y2: b.y,
      class: medium === "wifi" ? "link wifi" : "link",
    }));
  }
  for (const host of hosts.values()) map.append(drawHost(host));
  cropMap(map);
  $("machine").textContent = STRINGS.mapHelp;
}

// Small networks leave most of the map empty, so it shows only the used part.
function cropMap(map) {
  const boxes = [...map.querySelectorAll(".box, .here-back")].map((box) => {
    const [x, y, width, height] = ["x", "y", "width", "height"].map((name) => Number(box.getAttribute(name)));
    return { left: x, top: y, right: x + width, bottom: y + height };
  });
  const left = Math.min(...boxes.map((box) => box.left)) - 14;
  const top = Math.min(...boxes.map((box) => box.top)) - 14;
  const width = Math.max(...boxes.map((box) => box.right)) + 14 - left;
  const height = Math.max(...boxes.map((box) => box.bottom)) + 14 - top;
  map.setAttribute("viewBox", `${left} ${top} ${width} ${height}`);
  // Below this width the addresses are too small to read; the map scrolls instead.
  map.style.setProperty("--readable", `${Math.round(width * 0.58)}px`);
}

function drawHost(host) {
  const address = host.ifaces.length ? host.ifaces[0].ip : "";
  const more = address && host.ifaces.length > 1 ? ` +${host.ifaces.length - 1}` : "";
  const line = address + more;
  const width = Math.max(host.label.length * 14, line.length * 11, 130) + 24;
  const height = line ? 70 : 50;
  const x = Math.min(Math.max(host.x, width / 2 + 4), MAP_WIDTH - width / 2 - 4);
  const y = Math.min(Math.max(host.y, height / 2 + 26), MAP_HEIGHT - height / 2 - 4);
  const top = y - height / 2;

  const group = svg("g", {
    class: `host kind-${host.kind}`, "data-id": host.id, tabindex: "0", role: "button",
  });
  group.append(
    svg("rect", { class: "box", x: x - width / 2, y: top, width, height, rx: 9 }),
    svg("text", { class: "name", x, y: top + (line ? 29 : 33) }, host.label),
    svg("text", { class: "address", x, y: top + 54 }, line),
    svg("rect", { class: "here-back", x: x - 66, y: top - 22, width: 132, height: 22, rx: 5 }),
    svg("text", { class: "here", x, y: top - 5 }, STRINGS.here),
  );
  const show = () => { $("machine").textContent = describe(host); };
  group.addEventListener("focus", show);
  group.addEventListener("click", show);
  group.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    show();
  });
  return group;
}

function describe(host) {
  if (host.ifaces.length && !view.level.known) return STRINGS.machine(host.label, STRINGS.hiddenAddress);
  const addresses = host.ifaces.map((i) => `${i.name} ${i.ip}`).join(", ");
  return STRINGS.machine(host.label, addresses || STRINGS.noAddress);
}

function markCurrentMachine() {
  const scroller = $("map-scroll");
  for (const host of view.level.hosts) {
    const group = document.querySelector(`.host[data-id="${CSS.escape(host.id)}"]`);
    const isCurrent = host.id === view.status.machine;
    const moved = isCurrent && !group.classList.contains("current");
    group.classList.toggle("current", isCurrent);
    group.setAttribute("aria-label", describe(host) + (isCurrent ? `, ${STRINGS.hereLabel}` : ""));
    if (moved) {
      const box = group.getBoundingClientRect();
      const frame = scroller.getBoundingClientRect();
      scroller.scrollLeft += box.left + box.width / 2 - frame.left - frame.width / 2;
    }
  }
}

// A sandboxed frame blocks window.confirm(), so the page asks with a dialog.
function ask(question, yes, action) {
  const dialog = $("confirm");
  $("confirm-text").textContent = question;
  $("confirm-yes").textContent = yes;
  $("confirm-no").onclick = () => dialog.close();
  $("confirm-yes").onclick = () => {
    dialog.close();
    action();
  };
  dialog.showModal();
}

function openLevel(number) {
  const { level, mission } = view.status;
  const open = () => sendFromPanel(`level ${number}`);
  if (number === level && mission) return;
  if (mission && mission.number > 1) ask(STRINGS.switchAsk(number), STRINGS.switchYes(number), open);
  else open();
}

// A sandboxed frame without allow-forms blocks form submission, so the two
// input lines are not forms.
function onSend(input, button, action) {
  button.addEventListener("click", action);
  input.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || event.isComposing) return;
    event.preventDefault();
    action();
  });
}

function runTypedLine() {
  const line = $("command").value;
  $("command").value = "";
  if (line.trim() && typed[typed.length - 1] !== line) typed.push(line);
  typedAt = typed.length;
  draft = "";
  if (line.trim()) send(line);
  else print(view.status.prompt, "typed");
}

function recall(step) {
  const input = $("command");
  const target = typedAt + step;
  if (target < 0 || target > typed.length) return;
  if (typedAt === typed.length) draft = input.value;
  typedAt = target;
  input.value = typedAt === typed.length ? draft : typed[typedAt];
  input.setSelectionRange(input.value.length, input.value.length);
}

function fillStrings() {
  document.documentElement.lang = LANG;
  document.title = STRINGS.pageTitle;
  const labels = {
    title: "title", "loading-text": "loading", "loading-slow": "loadingSlow", retry: "retry",
    reset: "reset", hint: "hint", lecture: "lecture", "answer-label": "answerLabel",
    "answer-send": "send", "terminal-title": "terminal", "terminal-help": "terminalHelp",
    "command-send": "run", "map-title": "map", legend: "legend", "confirm-no": "cancel", language: "otherLanguage",
  };
  for (const [id, key] of Object.entries(labels)) $(id).textContent = STRINGS[key];
  $("levels").setAttribute("aria-label", STRINGS.levelsLabel);
}

function connectControls() {
  LEVEL_FILES.forEach((_, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.level = index + 1;
    button.addEventListener("click", () => openLevel(index + 1));
    $("levels").append(button);
  });
  $("reset").addEventListener("click", () => {
    ask(STRINGS.resetAsk, STRINGS.resetYes, () => sendFromPanel("reset"));
  });
  $("hint").addEventListener("click", () => sendFromPanel("hint"));
  $("next").addEventListener("click", () => sendFromPanel(`level ${view.status.level + 1}`));
  onSend($("answer"), $("answer-send"), () => {
    const text = $("answer").value.trim();
    if (text) sendFromPanel(`answer ${text}`);
  });
  onSend($("command"), $("command-send"), runTypedLine);
  $("command").addEventListener("keydown", (event) => {
    if (event.key === "ArrowUp" || event.key === "ArrowDown") {
      event.preventDefault();
      recall(event.key === "ArrowUp" ? -1 : 1);
    } else if (event.ctrlKey && event.key.toLowerCase() === "l") {
      event.preventDefault();
      $("output").replaceChildren();
    }
  });
}

function showFailure(error) {
  $("loading").hidden = true;
  $("game").hidden = true;
  $("failure-title").textContent = STRINGS.failTitle;
  $("failure-text").textContent = error.explanation || STRINGS.failEngine;
  $("failure-detail").textContent = lastLine(error);
  $("failure").hidden = false;
}

async function main() {
  fillStrings();
  $("retry").addEventListener("click", () => location.reload());
  const other = LANG === "it" ? "en" : "it";
  $("language").lang = other;
  $("language").addEventListener("click", () => { location.search = `?lang=${other}`; });
  const slow = setTimeout(() => { $("loading-slow").hidden = false; }, 4000);
  try {
    const textFiles = LANG === "en" ? [] : LEVEL_FILES.map((_, index) => textFile(LANG, index + 1));
    const files = Promise.all(["../engine.py", ...LEVEL_FILES, ...textFiles].map(fetchText));
    const [[engine, ...json], runtime] = await Promise.all([files, startPython()]);
    python = runtime;
    python.FS.writeFile("engine.py", engine);
    python.runPython(BRIDGE);
    const parsed = json.map((text) => JSON.parse(text));
    const levels = parsed.slice(0, LEVEL_FILES.length);
    const texts = parsed.slice(LEVEL_FILES.length);
    levelTitles = (texts.length ? texts : levels).map((level) => level.title);
    const note = startGame(JSON.stringify(levels), JSON.stringify(texts));

    connectControls();
    $("loading").hidden = true;
    $("game").hidden = false;
    $("reset").hidden = false;
    $("progress").hidden = false;
    render();
    print(view.level.intro);
    print(note, "note");
    // Inside a frame this would take the focus away from the page around it.
    if (window.top === window.self && matchMedia("(pointer: fine)").matches) $("command").focus();
  } catch (error) {
    showFailure(error);
  } finally {
    clearTimeout(slow);
  }
}

main();
