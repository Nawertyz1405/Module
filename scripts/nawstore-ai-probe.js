/* NawStore Locket — generateFilteredImage response PROBE (read-only, opt-in).
 *
 * Purpose: capture the EXACT shape of Locket's own generateFilteredImage response
 * so the AI client can return a response in the format the app actually accepts.
 *
 * Safety:
 *  - Runs only while capture mode is ON (status page sets nawstore_probe = "1").
 *    When off, it returns immediately and changes nothing.
 *  - It NEVER modifies Locket's real response ($done({}) passes it through unchanged),
 *    so the app's own built-in filter keeps working normally during capture.
 *  - It records ONLY the response's status, Content-Type, and the SHAPE of the JSON
 *    body (key names + value types). It never stores any value, image, URL or token.
 */
(function () {
    function walk(v, depth) {
        var t = v === null ? "null" : (Object.prototype.toString.call(v) === "[object Array]" ? "array" : typeof v);
        if (t === "object") {
            if (depth <= 0) return "{...}";
            var out = [], keys = [];
            for (var k in v) { if (Object.prototype.hasOwnProperty.call(v, k)) keys.push(k); }
            for (var i = 0; i < keys.length && i < 30; i++) {
                out.push(String(keys[i]).slice(0, 40) + ":" + walk(v[keys[i]], depth - 1));
            }
            return "{" + out.join(",") + "}";
        }
        if (t === "array") {
            if (!v.length) return "[]";
            if (depth <= 0) return "[..]";
            return "[" + v.length + "x " + walk(v[0], depth - 1) + "]";
        }
        return t; // string / number / boolean / null — TYPE ONLY, never the value
    }

    try {
        // Must be a RESPONSE script run; and capture must be explicitly enabled.
        if (typeof $response === "undefined" || !$response) return $done({});
        if (typeof $persistentStore === "undefined" || typeof $persistentStore.read !== "function") return $done({});
        if (String($persistentStore.read("nawstore_probe") || "") !== "1") return $done({});

        var status = $response.status || $response.statusCode || "";
        var contentType = "";
        try {
            var headers = $response.headers || {};
            for (var h in headers) {
                if (Object.prototype.hasOwnProperty.call(headers, h) && /^content-type$/i.test(h)) {
                    contentType = String(headers[h]).split(";")[0].trim();
                    break;
                }
            }
        } catch (ignoredHeaders) {}

        var shape;
        try {
            var raw = $response.body;
            if (typeof raw === "string" && raw.length > 0 && raw.length < 262144) {
                shape = walk(JSON.parse(raw), 6);
            } else if (typeof raw === "string") {
                shape = "(non-json len=" + raw.length + ")";
            } else {
                shape = "(no-body)";
            }
        } catch (ignoredParse) {
            shape = "(parse-fail)";
        }

        var record = "status=" + status + " ct=" + contentType + " " + shape;
        try { $persistentStore.write(String(record).slice(0, 800), "nawstore_ai_probe"); } catch (ignoredWrite) {}
    } catch (ignoredAll) {}

    // Always pass the real response through unchanged.
    return $done({});
})();
