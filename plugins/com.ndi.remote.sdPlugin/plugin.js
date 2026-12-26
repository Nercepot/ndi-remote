// NDI Remote - плагин FIFINE D6 (StreamDock, SDK v2)
// Host (fifine Control Deck) открывает connectElgatoStreamDeckSocket(...)
// из index.html; дальше обмен настройками и действия — через WebSocket.

var websocket = null;
var pluginUUID = null;
var settingsCache = {};   // context -> settings
var actionCache = {};     // context -> action UUID
var API = "http://127.0.0.1:18680";

var ACTION_BY_UUID = {
    "com.ndi.remote.cut": "cut",
    "com.ndi.remote.fade": "fade",
    "com.ndi.remote.pgm": "pgm",
    "com.ndi.remote.pvs": "pvs",
    "com.ndi.remote.prev": "prev",
    "com.ndi.remote.next": "next"
};

function shortName(name) {
    if (!name) return "";
    var parts = String(name).split(".");
    return parts[parts.length - 1];
}

function sendEvent(event, context, payload) {
    if (websocket && websocket.readyState === 1) {
        websocket.send(JSON.stringify({ event: event, context: context, payload: payload }));
    }
}

function setTitle(context, title) {
    sendEvent("setTitle", context, { title: title, target: 0 });
}

// Заголовок кнопки PGM/PVS:
// 1) задан источник вручную -> его имя;
// 2) задан резервный слот (1-5) -> имя источника из слота (по /sources);
// 3) иначе -> PGM / PVS.
function refreshTitle(context) {
    var act = ACTION_BY_UUID[actionCache[context]] || "";
    if (act !== "pgm" && act !== "pvs") return;
    var settings = settingsCache[context] || {};
    if (settings.source) {
        setTitle(context, shortName(settings.source));
        return;
    }
    var slot = parseInt(settings.slot, 10);
    if (!slot) {
        setTitle(context, act.toUpperCase());
        return;
    }
    fetch(API + "/sources")
        .then(function (r) { return r.json(); })
        .then(function (data) {
            var row = (act === "pgm" ? data.pgm_row : data.pvs_row) || [];
            var name = row[slot - 1];
            setTitle(context, name ? shortName(name) : "Слот " + slot);
        })
        .catch(function () { setTitle(context, "Слот " + slot); });
}

// Клик по кнопке -> HTTP POST в NDI Remote
function sendAction(action, context) {
    var settings = settingsCache[context] || {};
    var body = { action: action, context: context };
    if (settings.slot) body.slot = settings.slot;
    if (settings.source) body.source = settings.source;
    fetch(API + "/action", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
    }).catch(function (e) { console.error("NDI Remote: action failed", e); });
}

function handleEvent(json) {
    var event = json.event;
    var context = json.context;
    var action = json.action;

    if (event === "willAppear") {
        actionCache[context] = action;
        settingsCache[context] = json.payload || {};
        var act = ACTION_BY_UUID[action] || "";
        if (act === "prev" || act === "next") {
            setTitle(context, act === "prev" ? "\u25C0" : "\u25B6");
        } else if (act === "pgm" || act === "pvs") {
            refreshTitle(context);
        } else {
            setTitle(context, act.toUpperCase());
        }
    } else if (event === "keyDown") {
        var act2 = ACTION_BY_UUID[action] || "";
        sendAction(act2, context);
    } else if (event === "keyUp") {
        // не используем
    } else if (event === "didReceiveSettings") {
        actionCache[context] = action;
        settingsCache[context] = json.payload || {};
        refreshTitle(context);
    } else if (event === "sendToPlugin") {
        // Настройки из Property Inspector
        var p = json.payload || {};
        settingsCache[context] = settingsCache[context] || {};
        if (p.source !== undefined) settingsCache[context].source = p.source;
        if (p.slot !== undefined) settingsCache[context].slot = p.slot;
        refreshTitle(context);
    }
}

// Точка входа: хост вызывает connectSocket(...)
function connectElgatoStreamDeckSocket(inPort, inPluginUUID, inRegisterEvent, inInfo) {
    pluginUUID = inPluginUUID;
    websocket = new WebSocket("ws://127.0.0.1:" + inPort);

    websocket.onopen = function () {
        websocket.send(JSON.stringify({ event: inRegisterEvent, uuid: inPluginUUID }));
    };

    websocket.onmessage = function (evt) {
        try {
            handleEvent(JSON.parse(evt.data));
        } catch (e) {
            console.error("NDI Remote: bad message", e);
        }
    };
}

// Совместимость: хост может вызвать connectSocket(...)
function connectSocket(inPort, inPluginUUID, inRegisterEvent, inInfo) {
    connectElgatoStreamDeckSocket(inPort, inPluginUUID, inRegisterEvent, inInfo);
}