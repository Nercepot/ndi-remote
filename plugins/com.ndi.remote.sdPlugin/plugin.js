// NDI Remote — плагин FIFINE D6 (StreamDock, SDK v2)
// Хост (fifine Control Deck) внедряет вызов connectElgatoStreamDeckSocket(...)
// в загрузку index.html; обмен событиями идёт через WebSocket.

var websocket = null;
var pluginUUID = null;
var settingsCache = {};   // context -> settings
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

// Действие кнопки -> HTTP POST в NDI Remote
function sendAction(action, context) {
    var settings = settingsCache[context] || {};
    var body = { action: action, context: context };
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
        var settings = json.payload || {};
        settingsCache[context] = settings;
        var act = ACTION_BY_UUID[action] || "";
        var title = "";
        if (act === "pgm" || act === "pvs") title = shortName(settings.source);
        if (act === "prev" || act === "next") title = act === "prev" ? "\u25C0" : "\u25B6";
        setTitle(context, title || act.toUpperCase());
    } else if (event === "keyDown") {
        var act2 = ACTION_BY_UUID[action] || "";
        sendAction(act2, context);
    } else if (event === "keyUp") {
        // сброс подсветки не требуется
    } else if (event === "didReceiveSettings") {
        settingsCache[context] = json.payload || {};
        var act3 = ACTION_BY_UUID[action] || "";
        if (act3 === "pgm" || act3 === "pvs") {
            setTitle(context, shortName((json.payload || {}).source));
        }
    } else if (event === "sendToPlugin") {
        // сообщения от Property Inspector
        var p = json.payload || {};
        if (p.source !== undefined) {
            settingsCache[context] = settingsCache[context] || {};
            settingsCache[context].source = p.source;
            var act4 = ACTION_BY_UUID[action] || "";
            if (act4 === "pgm" || act4 === "pvs") setTitle(context, shortName(p.source));
        }
    }
}

// Вызывается хостом: порт WS, UUID плагина, событие регистрации, info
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

// Алиас: некоторые сборки хоста вызывают connectSocket(...)
function connectSocket(inPort, inPluginUUID, inRegisterEvent, inInfo) {
    connectElgatoStreamDeckSocket(inPort, inPluginUUID, inRegisterEvent, inInfo);
}
