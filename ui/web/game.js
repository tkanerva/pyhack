/*
 * PyHack's tiled window port, client side.
 *
 * The server has already done what src/display.c does: it decided the
 * glyph of every map square (Tile.glyph, the hero's *memory* of the
 * level) and turned each one into an index into NetHack's tile atlas
 * -- C's glyphmap[glyph].tileidx, which map_glyphinfo() hands to the
 * port.  What is left is the port's own two jobs (win/X11/winmap.c):
 *
 *     print_glyph()   keep the frame's tile index per cell
 *     map_update()    blit that tile out of the atlas
 *
 * Here the first is the JSON frame and the second is drawImage(); the
 * atlas is NetHack 5.0's own nhtiles.bmp: 16x16 squares, 40 to the row
 * (include/tile2x11.h), packed monsters / objects / other by
 * util/tile2bmp.  Nothing about the game is decided in this file --
 * a key press goes to the server, which steps the world and sends the
 * next frame back.  The one thing that is *not* one key press is the
 * answer to a question: C's getobj / getdir ask for a second keystroke
 * (`W<letter>`, `z<letter>` + the direction), so the frame carries the
 * question and renderPrompt() draws its answers as buttons -- clicking
 * one sends the same key a player would type.
 */
"use strict";

const ATLAS_URL = "/nhtiles.bmp";
// how many screen pixels one atlas pixel gets (the canvas itself stays
// at the atlas's own resolution, so the browser cannot resample the art)
const ZOOM = 2;

let atlas = null; // the nhtiles.bmp image, or null while it is missing
let frame = null; // the last frame from /api/state
// the '#' sequence being typed (null when no extended command is
// halfway through; extcmdKey owns it)
let extcmdBuffer = null;
// The extended commands (C: do_extcmd, cmd.c 455/1675): the browser
// reads one keystroke per keydown, so the '#' and the rest of the
// name arrive one POST at a time and the server never sees the '#kick'
// token command_for_key looks for.  The client accumulates them here:
// a '#' starts an extended command, and a known name completes it.
// C reads the name the same way (every letter typed after the '#'),
// so typing a letter that starts no name is a refusal there and here.
const EXTCMD = ["#kick", "#loot", "#talk", "#pray", "#offer", "#teleport", "#ride"];

// The canvas is created here rather than in index.html: it is the one
// thing this port is about, and a page with a <canvas> tag would hide
// the fact that its size comes from the map.
const canvas = document.createElement("canvas");
const ctx = canvas.getContext("2d");

/* ============================================================
 * The atlas
 * ============================================================ */

function loadAtlas() {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error("no tile atlas at " + ATLAS_URL));
    image.src = ATLAS_URL;
  });
}

/* ============================================================
 * Drawing (C: map_update, winmap.c 1526-1635)
 * ============================================================ */

function draw() {
  const size = frame.tile_size; // 16, win/share/tile.h
  const perRow = frame.tiles_per_row; // 40, include/tile2x11.h

  canvas.width = frame.width * size;
  canvas.height = frame.height * size;
  // the art is 16x16; any filtering turns it into mush
  ctx.imageSmoothingEnabled = false;
  ctx.fillStyle = "#000000";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  if (atlas === null) {
    return; // the notice line explains why
  }

  for (let y = 0; y < frame.height; y++) {
    const row = frame.tiles[y];
    for (let x = 0; x < frame.width; x++) {
      const tile = row[x];
      // the source square of a tile in the atlas (winmap.c 1570-1571)
      const srcX = (tile % perRow) * size;
      const srcY = Math.floor(tile / perRow) * size;
      const destX = x * size;
      const destY = y * size;
      ctx.drawImage(atlas, srcX, srcY, size, size, destX, destY, size, size);
    }
  }
}

/* ============================================================
 * The question (C: the getobj / getdir prompt)
 * ============================================================ */

// C asks for the second keystroke of `W<letter>` / `z<letter>` with a
// prompt on the bottom line and then reads a key (invent.c getobj,
// cmd.c getdir).  A page has no such line, so the server puts the
// question in the frame and this draws its answers as buttons -- and
// the keyboard still works, because a key press is the same POST.
function send(key) {
  sendKey(key).catch(reportError);
}

function renderPrompt() {
  const box = document.getElementById("prompt");
  box.textContent = "";
  if (frame.prompt === null) {
    box.hidden = true;
    return;
  }
  box.hidden = false;

  const text = document.createElement("p");
  text.className = "text";
  text.textContent = frame.prompt.text;
  box.appendChild(text);

  if (frame.prompt.kind === "text") {
    // C: getlin (windows.c 1868-1903) -- the answer is a whole line,
    // not a letter, so the page draws an input field and an OK button
    // (PLAN-ITEMS phase P); Enter submits, ESC cancels as always
    const row = document.createElement("p");
    row.className = "choices";
    const field = document.createElement("input");
    field.type = "text";
    field.className = "textline";
    field.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        send(field.value);
      }
    });
    row.appendChild(field);
    const ok = document.createElement("button");
    ok.type = "button";
    ok.textContent = "ok";
    ok.addEventListener("click", () => send(field.value));
    row.appendChild(ok);
    box.appendChild(row);
    field.focus();
    return;
  }

  const row = document.createElement("p");
  row.className = "choices";
  frame.prompt.choices.forEach((choice) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = choice.label;
    button.addEventListener("click", () => send(choice.key));
    row.appendChild(button);
  });
  // C: ESC is a quitchar of both prompts ("Never mind.")
  const cancel = document.createElement("button");
  cancel.type = "button";
  cancel.className = "cancel";
  cancel.textContent = "cancel (Esc)";
  cancel.addEventListener("click", () => send("Escape"));
  row.appendChild(cancel);
  box.appendChild(row);
}

/* ============================================================
 * The rest of the screen: status, log, pack
 * ============================================================ */

function line(parent, text) {
  const item = document.createElement("li");
  item.textContent = text;
  parent.appendChild(item);
}

function renderStatus() {
  // C's two tty status lines (botl.c do_statusline1 / do_statusline2,
  // the same two ui/console.py paints under the map): the server
  // builds them, the page shows them
  const statusLines = document.getElementById("statuslines");
  statusLines.textContent = "";
  line(statusLines, frame.statusline1);
  line(statusLines, frame.statusline2);

  const hero = frame.hero;
  const parts = [
    "HP " + hero.hp + "/" + hero.max_hp,
    "Lvl " + hero.level,
    "XP " + hero.xp,
    "Pw " + hero.pw + "/" + hero.max_pw,
    "AC " + hero.ac,
    hero.weapon,
  ];
  if (hero.hunger) {
    parts.push(hero.hunger);
  }
  if (hero.occupation) {
    parts.push(hero.occupation + "...");
  }
  document.getElementById("status").textContent =
    "Level " + frame.level + " of " + frame.max_level +
    " | turn " + frame.turn + " | " + parts.join(" | ");
}

function renderLists() {
  const log = document.getElementById("log");
  log.textContent = "";
  frame.messages.forEach((text) => line(log, text));

  const pack = document.getElementById("pack");
  pack.textContent = "";
  frame.inventory.forEach((text) => line(pack, text));

  const listing = document.getElementById("listing");
  listing.textContent = "";
  if (frame.listing.length === 0) {
    return;
  }
  const heading = document.createElement("h2");
  heading.textContent = "Listing";
  const list = document.createElement("ul");
  frame.listing.forEach((text) => line(list, text));
  listing.appendChild(heading);
  listing.appendChild(list);
}

function render() {
  draw();
  renderPrompt();
  renderStatus();
  renderLists();
  document.body.classList.toggle("over", frame.over);
  // the notice line holds the ending -- and, before there ever is one,
  // the start-up complaints (a missing atlas, a dead server)
  if (frame.epilogue) {
    document.getElementById("notice").textContent = frame.epilogue;
  }
}

/* ============================================================
 * Talking to the server
 * ============================================================ */

async function getFrame() {
  const response = await fetch("/api/state", { cache: "no-store" });
  return response.json();
}

async function sendKey(key) {
  const response = await fetch("/api/command", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ key: key }),
  });
  if (!response.ok) {
    return;
  }
  frame = await response.json();
  render();
}

/* ============================================================
 * Keys: one keystroke is one key, exactly as the console sends it
 * (a browser has no line input to read, so C's vi movement keys work
 * here as they do in the C game; ui/console.py has to spell the
 * arrows out instead)
 * ============================================================ */

const PASSTHROUGH = ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Escape"];

function onKeyDown(event) {
  if (event.ctrlKey || event.metaKey || event.altKey) {
    return;
  }
  // a text question (C: getlin) types its answer into the page's input
  // field (renderPrompt); the global key handler must not POST the
  // characters as keys -- only ESC (the quitchar) goes through
  if (frame !== null && frame.prompt !== null && frame.prompt.kind === "text") {
    if (event.key === "Escape") {
      event.preventDefault();
      send("Escape");
    }
    return;
  }
  const key = event.key;
  if (key.length !== 1 && !PASSTHROUGH.includes(key)) {
    return; // Shift, F5, ...
  }
  event.preventDefault();
  const toSend = extcmdKey(key);
  if (toSend === null) {
    return; // swallowed: the '#' sequence is still being typed
  }
  sendKey(toSend).catch(reportError);
}

// One keydown -> the key (or extended-command token) to POST, or null
// when the key only feeds the '#' sequence being typed (in which case
// nothing is sent yet).  C's do_extcmd reads the command name letter by
// letter after the '#', so the client does the same: '#' alone waits,
// and the letters that follow build one of EXTCMD -- a '#' or a letter
// that starts no name abandons the sequence (C's "That is not a known
// command."), and a completed name goes out as one POST.
//
// The '#' sequence is only read while the map is taking commands: at a
// question every key is the answer (C reads the answer, not a command),
// so the prompt buttons' own "#loot" / "#kick" keys are never eaten.
function extcmdKey(key) {
  if (frame !== null && frame.prompt !== null) {
    return key;
  }
  if (key === "#") {
    extcmdBuffer = "#";
    return null;
  }
  if (extcmdBuffer !== null && extcmdBuffer !== "") {
    extcmdBuffer += key;
    for (const name of EXTCMD) {
      if (name === extcmdBuffer) {
        extcmdBuffer = null;
        return name;
      }
      if (name.startsWith(extcmdBuffer)) {
        return null; // still typing: no command yet
      }
    }
    // a letter that completes no known name (C: extcmd's
    // "That is not a known command.") -- give up on the sequence
    extcmdBuffer = null;
    return key;
  }
  return key;
}

/* ============================================================
 * Start-up
 * ============================================================ */

function reportError(error) {
  const notice = document.getElementById("notice");
  notice.textContent = String(error) + " -- is the server still running?";
}

function reportMissingAtlas(error) {
  const notice = document.getElementById("notice");
  notice.textContent =
    String(error) +
    ". Build NetHack's tile bitmap (the server prints the commands), " +
    "then reload: cd NetHack/dat && make nhtiles.bmp";
}

async function main() {
  document.getElementById("screen").appendChild(canvas);

  frame = await getFrame();
  canvas.style.width = frame.width * frame.tile_size * ZOOM + "px";
  canvas.style.height = frame.height * frame.tile_size * ZOOM + "px";

  try {
    atlas = await loadAtlas();
  } catch (error) {
    reportMissingAtlas(error);
  }
  render();

  document.addEventListener("keydown", onKeyDown);
}

main().catch(reportError);
