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

function refreshSources() {
    fetch(API + "/sources")
        .then(function (r) { return r.json(); })
        .then(function (data) {
            var names = data.sources || [];
            var sel = document.getElementById("pgmSource");
            var sel2 = document.getElementById("pvsSource");
            sel.innerHTML = "";
            sel2.innerHTML = "";
            names.forEach(function (n) {
                var o1 = document.createElement("option");
                o1.value = n; o1.textContent = n;
                var o2 = document.createElement("option");
                o2.value = n; o2.textContent = n;
                sel.appendChild(o1);
                sel2.appendChild(o2);
            });
            var cur = (data.program || "") + "|" + (data.preview || "");
            setStatus("Подключено. Источников: " + names.length + " | PGM: " + (data.program || "-") + " | PVS: " + (data.preview || "-"), "ok");
            void cur;
        })
        .catch(function (e) {
            setStatus("NDI Remote недоступен: " + e, "err");
        });
}

function sendSource(value) {
    if (websocket && websocket.readyState === 1 && keyContext) {
        websocket.send(JSON.stringify({
            event: "sendToPlugin",
            context: keyContext,
            payload: { source: value }
        }));
    }
}

document.getElementById("pgmSource").addEventListener("change", function () { sendSource(this.value); });
document.getElementById("pvsSource").addEventListener("change", function () { sendSource(this.value); });

function connectSocket(inPort, inUUID, inRegisterEvent, inInfo, inActionInfo) {
    keyContext = inUUID;
    try {
        var info = JSON.parse(inActionInfo);
        actionUUID = info && info.action;
    } catch (e) { actionUUID = null; }

    // Показываем только нужный блок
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
                var src = (json.payload || {}).source;
                if (src) {
                    var sel = actionUUID === "com.ndi.remote.pvs"
                        ? document.getElementById("pvsSource")
                        : document.getElementById("pgmSource");
                    if (sel) sel.value = src;
                }
            }
        } catch (e) { /* ignore */ }
    };
}

refreshSources();
