/*
 * Locket Gold by Naw: remember the signed-in Locket username ON THIS DEVICE ONLY,
 * so the "Ngoại lệ" frames can be shown only to the allowed accounts.
 *
 * Read-only: the response is passed through unchanged. The account id is decoded
 * in memory from the request's own token to tell "my profile" from friends'
 * profiles; the token itself is never stored, logged or sent anywhere. Only the
 * lowercase username is kept in $persistentStore, and nothing leaves the phone.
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
        var asked = requestedUid();
        var data = JSON.parse($response.body || "null");
        var found = "", seen = 0;
        (function walk(node, depth) {
            if (found || !node || typeof node !== "object" || depth > 8 || ++seen > 5000) return;
            if (typeof node.username === "string" && /^[A-Za-z0-9._]{2,40}$/.test(node.username)) {
                var id = String(node.uid || node.user_uid || node.id || node.userId || "");
                if ((uid && id === uid) || (!id && uid && asked === uid)) { found = node.username; return; }
            }
            for (var k in node) if (Object.prototype.hasOwnProperty.call(node, k)) walk(node[k], depth + 1);
        })(data, 0);
        if (found) {
            store("nawstore_username", found.toLowerCase());
            store("nawstore_username_t", String(Date.now()));
        }
        store("nawstore_user_diag", path + (found ? ":ok" : uid ? ":no_match" : ":no_token"));
    } catch (e) {
        store("nawstore_user_diag", path + ":unreadable");
    }
    done();
})();
