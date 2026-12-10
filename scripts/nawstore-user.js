/*
 * Locket Gold by Naw: remember the signed-in Locket username ON THIS DEVICE ONLY,
 * so the "Ngoại lệ" frames can be shown only to the allowed accounts.
 *
 * Read-only: the response is passed through unchanged. The account id is decoded
 * in memory from the request's own token to tell "my profile" from friends'
 * profiles; the token itself is never stored, logged or sent anywhere. The
 * local profile ID and lowercase username are kept in $persistentStore, and nothing leaves the phone.
 */
(function () {
    function done() { $done({}); }
    function store(key, value) { try { $persistentStore.write(value, key); } catch (e) {} }
    function b64(s) {  // JavaScriptCore has no atob; the JWT payload is ASCII JSON.
        var abc = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/", out = "", bits = 0, val = 0;
        for (var i = 0; i < s.length; i++) {
            var c = abc.indexOf(s.charAt(i));
            if (c < 0) continue;
            val = (val << 6) | c; bits += 6;
            if (bits >= 8) { bits -= 8; out += String.fromCharCode((val >> bits) & 255); }
        }
        return out;
    }
    function myUid() {
        try {
            var h = $request.headers || {};
            var auth = String(h.Authorization || h.authorization || "");
            var part = auth.replace(/^Bearer\s+/i, "").split(".")[1];
            if (!part) return "";
            part = part.replace(/-/g, "+").replace(/_/g, "/");
            while (part.length % 4) part += "=";
            var json = b64(part);
            if (!json) return "";
            var claims = JSON.parse(json);
            return String(claims.user_id || claims.sub || "");
        } catch (e) { return ""; }
    }
    function requestedUid() {
        try {
            var b = JSON.parse($request.body || "null");
            var d = (b && b.data) || b || {};
            return String(d.user_uid || d.uid || d.userId || "");
        } catch (e) { return ""; }
    }
    var path = String($request.url || "").replace(/^https?:\/\/[^/]+/, "").split("?")[0].slice(0, 60);
    try {
        var uid = myUid();
        var previousUid = $persistentStore.read("nawstore_profile_owner") || "";
        if (uid !== previousUid || !uid) {
            ["nawstore_username", "nawstore_username_t", "nawstore_pb_session", "nawstore_ai_last"].forEach(function (key) {
                if ($persistentStore.read(key)) store(key, "");
            });
            store("nawstore_profile_owner", uid);
        }
        var asked = requestedUid();
        var data = JSON.parse($response.body || "null");
        var found = "", seen = 0, names = [], singleHasId = false, idKeys = "";
        var ID_KEYS = ["uid", "user_uid", "userUid", "user_id", "userId", "id", "localId"];
        (function walk(node, depth) {
            if (found || !node || typeof node !== "object" || depth > 8 || ++seen > 5000) return;
            var name = typeof node.username === "string" ? node.username.trim().replace(/^@/, "").toLowerCase() : "";
            if (/^[a-z0-9._]{2,40}$/.test(name)) {
                var keys = ID_KEYS.filter(function (k) { return typeof node[k] === "string" && node[k]; });
                if (!names.length) idKeys = keys.join("+") || "none";
                names.push(name);
                singleHasId = keys.length > 0;
                if (uid && keys.some(function (k) { return node[k] === uid; })) { found = name; return; }
            }
            for (var k in node) if (Object.prototype.hasOwnProperty.call(node, k)) walk(node[k], depth + 1);
        })(data, 0);
        // Asked for my own profile and the answer holds exactly one username: that is mine.
        if (!found && uid && asked === uid && !singleHasId && names.length === 1) found = names[0];
        if (found) {
            store("nawstore_username", found.toLowerCase());
            store("nawstore_username_t", String(Date.now()));
        }
        // Diagnostic: key names and counts only, never ids, tokens or other people's usernames.
        var who = !asked ? "none" : asked === uid ? "self" : "other";
        store("nawstore_user_diag", path + (found ? ":ok" : uid ? ":no_match" : ":no_token") +
            ":ask=" + who + ":n=" + names.length + ":k=" + (idKeys || "-"));
    } catch (e) {
        store("nawstore_user_diag", path + ":unreadable");
    }
    done();
})();
