(function () {
  const DATA = __DATA__;
  const PANELS = DATA.panels;
  const sessions = DATA.sessions;
  const pretty = function (panel) { return panel.replace("-", "\u2212"); };
  const COLORS = ["#338ced", "#f0702c", "#465062"];
  const NAMES = ["Good", "Weak", "Low"];
  const GLYPHS = ["\u2713", "!", "\u2013"];

  let sessionIndex = 0;
  let currentTime = 600;
  let playing = false;
  let lastFrame = null;
  let rotX = -18;
  let rotY = -32;
  let draggingStrips = false;
  let draggingCube = false;
  let lastX = 0;
  let lastY = 0;
  let maxTime = 600;
  let eclipseTimes = new Set();
  let viewMode = "satellite";
  const ECLIPSE_COLOR = "#7357d8";

  const cube = document.getElementById("cube");
  const list = document.getElementById("list");
  const strips = document.getElementById("strips");
  const when = document.getElementById("when");
  const play = document.getElementById("play");
  const sessionsEl = document.getElementById("sessions");
  const orbit = document.getElementById("orbit");
  const orbitSat = document.getElementById("orbit-sat");
  const spaceHint = document.getElementById("space-hint");
  const viewSeg = document.querySelector(".view-seg");

  const faceDefs = [
    ["+Z", "rotateX(90deg) translateZ(86px)", ""],
    ["+X", "translateZ(86px)", ""],
    ["+Y", "rotateY(90deg) translateZ(86px)", ""],
    ["-X", "rotateY(-90deg) translateZ(86px)", ""],
    ["-Z", "rotateY(180deg) translateZ(86px)", ""],
    ["-Y", "rotateX(-90deg) translateZ(86px)", "none"]
  ];

  cube.innerHTML = faceDefs.map(function (face) {
    const panel = face[0];
    const transform = face[1];
    const cls = face[2];
    const value = cls ? "no panel" : "";
    return '<div class="face ' + cls + '" data-panel="' + panel + '" style="transform:' +
      transform + ';"><b>' + pretty(panel) + '</b><span>' + value + '</span></div>';
  }).join("");

  const faces = {};
  cube.querySelectorAll(".face").forEach(function (element) {
    faces[element.dataset.panel] = element;
  });

  function sessionMax(session) {
    let result = 0;
    for (const panel of PANELS) {
      const points = session.panels[panel];
      if (points.length) {
        result = Math.max(result, points[points.length - 1][0]);
      }
    }
    return result;
  }

  function readingAt(points, time) {
    if (!points.length) return [0, 0, 2];
    let lo = 0;
    let hi = points.length - 1;
    while (lo < hi) {
      const mid = Math.ceil((lo + hi) / 2);
      if (points[mid][0] <= time) lo = mid;
      else hi = mid - 1;
    }
    return points[lo];
  }

  function formatWhen(time) {
    const total = Math.floor(Math.max(0, time));
    return Math.floor(total / 60) + " min " + (total % 60) + " s after the start";
  }

  function updatePlayButton() {
    if (playing) {
      play.innerHTML = '<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M2 1h3v12H2zM9 1h3v12H9z"/></svg>Pause';
    } else {
      play.innerHTML = '<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M3 1l10 6-10 6z"/></svg>Play';
    }
  }

  function buildSessions() {
    sessionsEl.innerHTML = sessions.map(function (session, index) {
      const active = index === sessionIndex;
      const pressed = active ? ' class="active" aria-pressed="true"' : ' aria-pressed="false"';
      return '<button type="button" data-i="' + index + '"' + pressed + '>' + session.label + '</button>';
    }).join("");
    sessionsEl.querySelectorAll("button").forEach(function (button) {
      button.addEventListener("click", function () {
        sessionIndex = Number(button.dataset.i);
        currentTime = Math.min(600, sessionMax(sessions[sessionIndex]));
        playing = false;
        updatePlayButton();
        buildSessions();
        buildStrips();
        updateView();
      });
    });
  }

  function formatClock(time) {
    const total = Math.max(0, Math.floor(time));
    const minutes = Math.floor(total / 60);
    const seconds = total % 60;
    return minutes + ":" + String(seconds).padStart(2, "0");
  }

  function computeDarkTimes(session) {
    const counts = {};
    for (const panel of PANELS) {
      for (const p of session.panels[panel]) {
        const t = p[0];
        if (!counts[t]) counts[t] = { total: 0, low: 0 };
        counts[t].total += 1;
        if (p[1] < 1500) counts[t].low += 1;
      }
    }
    const dark = new Set();
    for (const t of Object.keys(counts)) {
      const c = counts[t];
      if (c.total === PANELS.length && c.low === c.total) dark.add(Number(t));
    }
    return dark;
  }

  function pointKind(p, darkTimes) {
    const code = p[2];
    if (code === 0) return "good";
    if (code === 1) return "weak";
    return darkTimes.has(p[0]) ? "eclipse" : "low";
  }

  const KIND_LABELS = {
    good: "Good",
    weak: "Weak/anomaly",
    low: "Low",
    eclipse: "Eclipse"
  };

  function eclipseRuns(times) {
    const sorted = Array.from(times).map(Number).sort(function (a, b) { return a - b; });
    const runs = [];
    let start = null;
    let prev = null;
    for (const t of sorted) {
      if (start === null) {
        start = t;
        prev = t;
      } else if (t - prev <= 5) {
        prev = t;
      } else {
        runs.push([start, Math.min(prev + 5, maxTime)]);
        start = t;
        prev = t;
      }
    }
    if (start !== null) runs.push([start, Math.min(prev + 5, maxTime)]);
    return runs;
  }

  function buildStrips() {
    const session = sessions[sessionIndex];
    maxTime = sessionMax(session);
    const darkTimes = computeDarkTimes(session);
    eclipseTimes = darkTimes;
    const rows = [];
    for (const panel of PANELS) {
      const points = session.panels[panel];
      const segments = [];
      if (points.length) {
        let from = points[0][0];
        let kind = pointKind(points[0], darkTimes);
        let sumV = points[0][1];
        let sumI = points[0][3] || 0;
        let count = 1;
        for (let i = 1; i < points.length; i += 1) {
          const t = points[i][0];
          const nextKind = pointKind(points[i], darkTimes);
          if (t > from && nextKind !== kind) {
            segments.push([from, t, kind, sumV / count, sumI / count]);
            from = t;
            kind = nextKind;
            sumV = points[i][1];
            sumI = points[i][3] || 0;
            count = 1;
          } else {
            sumV += points[i][1];
            sumI += points[i][3] || 0;
            count += 1;
          }
        }
        segments.push([from, maxTime, kind, sumV / count, sumI / count]);
      }
      const marks = [];
      for (const segment of segments) {
        const left = Math.max(0, Math.min(100, (segment[0] / maxTime) * 100));
        const width = Math.max(0, Math.min(100 - left, ((segment[1] - segment[0]) / maxTime) * 100));
        const segKind = segment[2];
        const label = KIND_LABELS[segKind] || segKind;
        const title = pretty(panel) + " " + formatClock(segment[0]) + "–" + formatClock(segment[1]) +
          " · " + label + " · " + (segment[3] / 1000).toFixed(1) + " V, " + segment[4].toFixed(0) + " mA avg";
        marks.push('<i class="' + segKind + '" title="' + title + '" style="left:' + left + '%;width:' + width + '%;"></i>');
      }
      rows.push('<div class="strip"><b>' + pretty(panel) + '</b><div class="strip-track">' + marks.join("") + '</div></div>');
    }
    const minutes = Math.round(maxTime / 300) * 5;
    const phaseLabels = eclipseRuns(darkTimes).map(function (run) {
      const center = (run[0] + run[1]) / 2;
      const frac = Math.max(0, Math.min(1, center / maxTime));
      const mins = Math.round((run[1] - run[0]) / 60);
      return '<span class="eclipse-label" data-frac="' + frac.toFixed(4) + '">Eclipse, ' + mins + ' min</span>';
    }).join("");
    strips.innerHTML = rows.join("") + '<div class="ticks"><span>Start</span><span>' + minutes + ' minutes</span></div>' + phaseLabels + '<div id="head"></div>';
    strips.setAttribute("aria-valuemax", String(maxTime));
  }

  function updateHead() {
    const track = strips.querySelector(".strip-track");
    const head = document.getElementById("head");
    if (!track || !head) return;
    const stripRect = strips.getBoundingClientRect();
    const trackRect = track.getBoundingClientRect();
    const fraction = Math.max(0, Math.min(1, currentTime / maxTime));
    head.style.left = (trackRect.left - stripRect.left + fraction * trackRect.width) + "px";
    strips.querySelectorAll(".eclipse-label").forEach(function (label) {
      const labelFraction = parseFloat(label.dataset.frac || "0");
      label.style.left = (trackRect.left - stripRect.left + labelFraction * trackRect.width) + "px";
    });
    strips.setAttribute("aria-valuenow", String(Math.round(currentTime)));
    strips.setAttribute("aria-valuetext", formatWhen(currentTime));
  }

  function updateOrbit(time, eclipse) {
    if (!orbitSat) return;
    const fraction = Math.max(0, Math.min(1, time / maxTime));
    const angle = fraction * Math.PI * 2 + Math.PI;
    const x = 250 + 150 * Math.cos(angle);
    const y = 190 + 58 * Math.sin(angle);
    orbitSat.setAttribute("transform", "translate(" + x.toFixed(1) + "," + y.toFixed(1) + ")");
    orbitSat.dataset.eclipse = eclipse ? "true" : "false";
  }

  function updateView() {
    const session = sessions[sessionIndex];
    const rows = [];
    let eclipseNow = false;
    for (const panel of PANELS) {
      const reading = readingAt(session.panels[panel], currentTime);
      const code = reading[2];
      const pTime = reading[0];
      const eclipse = code === 2 && eclipseTimes.has(pTime);
      if (eclipse) eclipseNow = true;
      const kind = code === 0 ? "good" : code === 1 ? "weak" : eclipse ? "eclipse" : "low";
      const color = kind === "eclipse" ? ECLIPSE_COLOR : COLORS[code];
      const label = kind === "eclipse" ? "Eclipse" : NAMES[code];
      const glyph = kind === "eclipse" ? "☾" : GLYPHS[code];
      const face = faces[panel];
      if (face) {
        face.style.setProperty("--fill", color);
        face.querySelector("span").textContent = (reading[1] / 1000).toFixed(1) + " V";
      }
      const fill = Math.max(0, Math.min(100, (reading[1] / 6000) * 100));
      const rowClass = "row" + (code === 1 ? " alert" : "") + (kind === "eclipse" ? " eclipse" : "");
      rows.push(
        '<div class="' + rowClass + '"><b>' + pretty(panel) +
        '</b><span class="chip ' + kind + '"><i>' + glyph + '</i>' + label +
        '</span><span class="track"><i class="' + kind + '" style="width:' + fill.toFixed(1) +
        '%;"></i></span><span class="v">' + (reading[1] / 1000).toFixed(1) + ' V</span></div>'
      );
    }
    list.innerHTML = rows.join("");
    when.innerHTML = formatClock(currentTime) + ' <span>of ' + formatClock(maxTime) + ' minutes</span>';
    updateHead();
    updateOrbit(currentTime, eclipseNow);
  }

  if (viewSeg) {
    viewSeg.addEventListener("click", function (event) {
      const button = event.target.closest("button[data-view]");
      if (!button) return;
      viewMode = button.dataset.view;
      viewSeg.querySelectorAll("button").forEach(function (b) { b.classList.toggle("active", b === button); });
      const orbitMode = viewMode === "orbit";
      if (orbit) orbit.hidden = !orbitMode;
      if (cube) cube.hidden = orbitMode;
      if (spaceHint) spaceHint.hidden = orbitMode;
    });
  }

  const intro = document.getElementById("ld-intro");
  const introOpen = document.getElementById("ld-open");
  let introSeen = false;
  try { introSeen = window.sessionStorage.getItem("uguisuIntroSeen") === "1"; } catch (error) {}
  if (intro && introSeen) intro.hidden = true;
  if (introOpen && intro) {
    introOpen.addEventListener("click", function () {
      intro.classList.add("ld-out");
      try { window.sessionStorage.setItem("uguisuIntroSeen", "1"); } catch (error) {}
      window.setTimeout(function () { intro.hidden = true; }, 650);
    });
  }

  function tick(now) {
    if (!playing) return;
    if (lastFrame === null) lastFrame = now;
    const dt = (now - lastFrame) / 1000;
    lastFrame = now;
    currentTime += dt * (maxTime / 30);
    if (currentTime >= maxTime) {
      currentTime = maxTime;
      playing = false;
      updatePlayButton();
    }
    updateView();
    if (playing) requestAnimationFrame(tick);
  }

  function setTime(time) {
    currentTime = Math.max(0, Math.min(maxTime, time));
    updateView();
  }

  function stripsTimeFromEvent(event) {
    const track = strips.querySelector(".strip-track");
    if (!track) return;
    const rect = track.getBoundingClientRect();
    const fraction = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
    setTime(fraction * maxTime);
  }

  strips.addEventListener("pointerdown", function (event) {
    draggingStrips = true;
    strips.setPointerCapture(event.pointerId);
    playing = false;
    updatePlayButton();
    stripsTimeFromEvent(event);
    event.preventDefault();
  });
  strips.addEventListener("pointermove", function (event) {
    if (draggingStrips) stripsTimeFromEvent(event);
  });
  strips.addEventListener("pointerup", function () { draggingStrips = false; });
  strips.addEventListener("pointercancel", function () { draggingStrips = false; });
  strips.addEventListener("keydown", function (event) {
    if (event.key === "ArrowRight") { setTime(currentTime + 5); event.preventDefault(); }
    else if (event.key === "ArrowLeft") { setTime(currentTime - 5); event.preventDefault(); }
    else if (event.key === "Home") { setTime(0); event.preventDefault(); }
    else if (event.key === "End") { setTime(maxTime); event.preventDefault(); }
  });

  play.addEventListener("click", function () {
    if (playing) {
      playing = false;
      updatePlayButton();
      return;
    }
    if (currentTime >= maxTime) currentTime = 0;
    playing = true;
    lastFrame = null;
    updatePlayButton();
    requestAnimationFrame(tick);
  });

  const space = document.getElementById("space");
  space.addEventListener("pointerdown", function (event) {
    if (event.target.closest(".view-seg, button, a, input")) return;
    draggingCube = true;
    lastX = event.clientX;
    lastY = event.clientY;
    space.setPointerCapture(event.pointerId);
  });
  space.addEventListener("pointermove", function (event) {
    if (!draggingCube) return;
    rotY += (event.clientX - lastX) * 0.35;
    rotX = Math.max(-70, Math.min(70, rotX - (event.clientY - lastY) * 0.3));
    lastX = event.clientX;
    lastY = event.clientY;
    cube.style.transform = "rotateX(" + rotX + "deg) rotateY(" + rotY + "deg)";
  });
  space.addEventListener("pointerup", function () { draggingCube = false; });
  space.addEventListener("pointercancel", function () { draggingCube = false; });

  window.addEventListener("resize", updateHead);
  cube.style.transform = "rotateX(" + rotX + "deg) rotateY(" + rotY + "deg)";
  buildSessions();
  buildStrips();
  currentTime = Math.min(600, maxTime);
  updatePlayButton();
  updateView();
})();
