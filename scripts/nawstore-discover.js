/* NawStore Locket — upload-endpoint DISCOVERY probe (read-only, opt-in).
 *
 * Why: AI/fortune filters route through Locket's generateFilteredImage, which the
 * server rejects for non-subscribers, so Locket aborts BEFORE any upload — our
 * apply-on-send hook never fires. Reverse-engineering notes say the photo bytes go
 * to a Firebase Storage bucket (locket-img) via a resumable upload, and the moment
 * is then announced with postMomentV2. This probe records WHERE those requests go so
 * the swap hook can target the real endpoint.
 *
 * Safety:
 *  - Runs only while capture mode is ON (status page sets nawstore_probe = "1").
 *  - NEVER modifies the request ($done({}) passes it through unchanged).
 *  - Records ONLY: method, host, path (query string stripped — signed tokens live
 *    there), Content-Type, body size, and for JSON bodies the top-level KEY NAMES
 *    (never values). No photo, URL, token, caption or personal value is ever stored.
 *  - Scoped by the module rules to Locket buckets / moment endpoints only.
 */
(function () {
    function bodySize(b) {
        try {
            if (b == null) return 0;
            if (typeof b === "string") return b.length;
            if (typeof b.byteLength === "number") return b.byteLength;
            if (typeof b.length === "number") return b.length;
        } catch (e) {}
        return -1;
    }

    // JSON top-level key names only (no values), to find the thumbnail/url field.
    function keyShape(raw) {
        try {
            if (typeof raw !== "string" || !raw || raw.length > 262144) return "";
            var first = raw.charAt(0);
            if (first !== "{" && first !== "[") return "";
            var parsed = JSON.parse(raw);
            var target = parsed;
            // Locket often wraps payloads in {data:{...}}.
            if (target && typeof target === "object" && target.data && typeof target.data === "object") {
                target = target.data;
            }
            if (!target || typeof target !== "object") return "";
            var keys = [];
            for (var k in target) {
                if (Object.prototype.hasOwnProperty.call(target, k)) keys.push(String(k).slice(0, 40));
                if (keys.length >= 24) break;
            }
            return keys.length ? "{" + keys.join(",") + "}" : "";
        } catch (e) { return ""; }
    }

    try {
        if (typeof $response !== "undefined" || typeof $request === "undefined" || !$request) return $done({});
        if (typeof $persistentStore === "undefined" || typeof $persistentStore.read !== "function") return $done({});
        if (String($persistentStore.read("nawstore_probe") || "") !== "1") return $done({});

        var url = String($request.url || "");
        var method = String($request.method || "?").toUpperCase();

        // Strip scheme and query string (query holds signed upload tokens).
        var noScheme = url.replace(/^https?:\/\//i, "");
        var hostPath = noScheme.split("?")[0].split("#")[0];
        if (hostPath.length > 120) hostPath = hostPath.slice(0, 120) + "…";

        var headers = $request.headers || {};
        var ctype = "";
        for (var h in headers) {
            if (Object.prototype.hasOwnProperty.call(headers, h) && /^content-type$/i.test(h)) {
                ctype = String(headers[h]).split(";")[0].trim().slice(0, 40);
                break;
            }
        }

        var size = bodySize($request.body);
        var shape = (ctype.indexOf("json") !== -1 || (typeof $request.body === "string")) ? keyShape($request.body) : "";

        var line = method + " " + hostPath + " | ct=" + (ctype || "?") + " | " + size + "b" + (shape ? " " + shape : "");

        var prev = "";
        try { prev = String($persistentStore.read("nawstore_discover") || ""); } catch (e) {}
        var lines = prev ? prev.split("\n") : [];
        // De-dup consecutive identical endpoints (ignore size) to keep the buffer readable.
        var sig = method + " " + hostPath.split("/").slice(0, 4).join("/");
        if (!lines.length || lines[lines.length - 1].indexOf(sig) !== 0) {
            lines.push(line);
        } else {
            lines[lines.length - 1] = line; // refresh with latest size/shape
        }
        if (lines.length > 12) lines = lines.slice(lines.length - 12);
        try { $persistentStore.write(lines.join("\n").slice(0, 2000), "nawstore_discover"); } catch (e) {}
    } catch (ignoredAll) {}

    return $done({});
})();
