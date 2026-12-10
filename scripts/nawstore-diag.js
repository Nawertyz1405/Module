/*
 * NawStore — "Chẩn đoán bộ lọc" (filter diagnostics), read-only.
 *
 * Runs on Locket's own generateFilteredImage request and response and changes
 * NOTHING: the request still goes to Locket and the answer comes back untouched.
 * It records only the SHAPE of both on this phone, so the NawStore filter module
 * can answer in the format Locket really accepts:
 *   - field names, value types, string lengths, array sizes;
 *   - for links: only the host name (never the path, query or token);
 *   - short values only for status-like fields (status, code, error, ...).
 * Nothing is sent anywhere; the result is shown on http://nawstore-locket.invalid/.
 */
(function () {
    var STATUS_KEYS = /^(status|state|code|type|kind|format|mime_?type|content_?type|error|message|reason|success|ok)$/i;

    function shape(value, key, depth, budget) {
        if (budget.n-- <= 0) return "…";
        if (value === null) return "null";
        if (Array.isArray(value)) {
            if (depth >= 5) return "array(" + value.length + ")";
            return value.length ? ["array(" + value.length + ")", shape(value[0], key, depth + 1, budget)] : "array(0)";
        }
        switch (typeof value) {
            case "boolean": return "bool:" + value;
            case "number": return STATUS_KEYS.test(key) ? "num:" + value : "num";
            case "string":
                var m = /^https?:\/\/([^\/?#:]+)/i.exec(value);
                if (m) return "url(" + m[1].toLowerCase() + ")";
                var d = /^data:([a-z]+\/[a-z0-9.+-]+)/i.exec(value);
                if (d) return "data-uri(" + d[1] + "," + value.length + ")";
                if (STATUS_KEYS.test(key) && value.length <= 80) return "str:" + value;
                if (value.length > 200 && /^[A-Za-z0-9+\/=_-]+$/.test(value)) return "base64?(" + value.length + ")";
                return "str(" + value.length + ")";
            case "object":
                if (depth >= 5) return "object(" + Object.keys(value).length + " keys)";
                var out = {};
                Object.keys(value).slice(0, 40).forEach(function (k) { out[k] = shape(value[k], k, depth + 1, budget); });
                return out;
        }
        return typeof value;
    }

    function describe(body) {
        if (typeof body !== "string" || !body) return { body: "empty" };
        try { return { json: shape(JSON.parse(body), "", 0, { n: 400 }) }; }
        catch (e) { return { body: "not-json(" + body.length + ")" }; }
    }

    function header(h, name) {
        h = h || {};
        for (var k in h) if (Object.prototype.hasOwnProperty.call(h, k) && k.toLowerCase() === name) return String(h[k]).slice(0, 60);
        return "";
    }

    try {
        var host = (/^https?:\/\/([^\/?#:]+)/i.exec(String($request.url || "")) || [])[1] || "";
        var record = { t: new Date().toISOString(), host: host };
        if (typeof $response === "undefined") {
            record.side = "request";
            record.method = String($request.method || "");
            record.contentType = header($request.headers, "content-type");
            record.shape = describe($request.body);
            $persistentStore.write(JSON.stringify(record).slice(0, 6000), "nawstore_diag_request");
        } else {
            record.side = "response";
            record.status = Number($response.status || $response.statusCode || 0);
            record.contentType = header($response.headers, "content-type");
            record.length = typeof $response.body === "string" ? $response.body.length : 0;
            record.shape = describe($response.body);
            $persistentStore.write(JSON.stringify(record).slice(0, 6000), "nawstore_diag_response");
        }
    } catch (e) {}
    $done({});
})();
