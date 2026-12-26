// Property Inspector NDI Remote
// Хост вызывает connectSocket(port, keyUUID, registerEvent, info, actionInfoJSON)

var websocket = null;
var keyContext = null;
var actionUUID = null;
var API = "http://127.0.0.1:18680";

function setStatus(text, cls) {
    var el = document.getElementById("status");
    el.textContent = text;
    el.className = "status " + (cls || "");
}

function esc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// Сводка занятых резервных слотов (ряды приходят из /sources)
function renderSlots(data) {
    var el = document.getElementById("slotsInfo");
    var pgm = data.pgm_row || [];
    var pvs = data.pvs_row || [];
    if (!pgm.length && !pvs.length) { el.style.display = "none"; return; }
    var html = "<table>";
    for (var i = 0; i < 5; i++) {
        html += "<tr><td class='n'>" + (i + 1) + "</td>"
              + "<td class='pgm'>" + esc(pgm[i] || "—") + "</td>"
              + "<td class='pvs'>" + esc(pvs[i] || "—") + "</td></tr>";
    }
    html += "</table>";
    el.innerHTML = html;
    el.style.display = "block";
}

function refreshSources() {
    fetch(API + "/sources")
        .then(function (r) { return r.json(); })
        .then(function (data) {
            var names = data.sources || [];
            var sels = [document.getElementById("pgmSource"), document.getElementById("pvsSource")];
            sels.forEach(function (sel) {
                if (!sel) return;
                sel.innerHTML = "";
                names.forEach(function (n) {
                    var o = document.createElement("option");
                    o.value = n; o.textContent = n;
                    sel.appendChild(o);
                });
            });
            renderSlots(data);
            setStatus("Подключено. Источников: " + names.length
                + " | PGM: " + (data.program || "-")
                + " | PVS: " + (data.preview || "-"), "ok");
        })
        .catch(function (e) {
            setStatus("NDI Remote недоступен: " + e, "err");
        });
}

function sendSetting(key, value) {
    if (websocket && websocket.readyState === 1 && keyContext) {
        var payload = {};
        payload[key] = value;
        websocket.send(JSON.stringify({
            event: "sendToPlugin",
            context: keyContext,
            payload: payload
        }));
    }
}

document.getElementById("pgmSlot").addEventListener("change", function () { sendSetting("slot", this.value); });
document.getElementById("pgmSource").addEventListener("change", function () { sendSetting("source", this.value); });
document.getElementById("pvsSlot").addEventListener("change", function () { sendSetting("slot", this.value); });
document.getElementById("pvsSource").addEventListener("change", function () { sendSetting("source", this.value); });

function connectSocket(inPort, inUUID, inRegisterEvent, inInfo, inActionInfo) {
    keyContext = inUUID;
    try {
        var info = JSON.parse(inActionInfo);
        actionUUID = info && info.action;
    } catch (e) { actionUUID = null; }

    // Показываем только нужный блок настройки
    if (actionUUID === "com.ndi.remote.pgm") {
        document.getElementById("pgmBlock").style.display = "block";
    } else if (actionUUID === "com.ndi.remote.pvs") {
        document.getElementById("pvsBlock").style.display = "block";
    }

    websocket = new WebSocket("ws://127.0.0.1:" + inPort);
    websocket.onopen = function () {
        websocket.send(JSON.stringify({ event: inRegisterEvent, uuid: inUUID }));
    };
    websocket.onmessage = function (evt) {
        try {
            var json = JSON.parse(evt.data);
            if (json.event === "didReceiveSettings") {
                var p = json.payload || {};
                var isPvs = actionUUID === "com.ndi.remote.pvs";
                var slotSel = document.getElementById(isPvs ? "pvsSlot" : "pgmSlot");
                var srcSel = document.getElementById(isPvs ? "pvsSource" : "pgmSource");
                if (slotSel && p.slot !== undefined) slotSel.value = String(p.slot || "");
                if (srcSel && p.source) srcSel.value = p.source;
            }
        } catch (e) { /* ignore */ }
    };
}

refreshSources();