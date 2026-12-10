/* NawStore Locket — apply-on-send image swap (Plan B).
 *
 * Why: Locket rejects any response we synthesize for generateFilteredImage, so we
 * cannot deliver a filtered preview that way. Instead, when the user picks a NawStore
 * effect, nawstore-ai-client.js records the choice (nawstore_pending). Here, when the
 * user POSTS the photo, we send the captured image's bytes to the backend, which
 * returns the filtered image, and we swap it into the upload. Friends then see the
 * filtered photo. No URL contract to guess.
 *
 * Safety / correctness:
 *  - Acts ONLY when a fresh nawstore_pending exists; otherwise the upload passes
 *    through untouched, so ordinary (unfiltered) posts are never altered.
 *  - JSON requests (captions, likes, config) are skipped.
 *  - The pending choice is consumed (cleared) after one upload, so a later unfiltered
 *    post is not accidentally filtered.
 *  - On any backend error the original image is sent unchanged (never blocks posting).
 *  - No photo, URL or token is ever stored; only small metadata for the status page.
 */
(function () {
    var BACKEND_ORIGIN = "https://naw-locket-photobooth.onrender.com";
    var APP_TOKEN = "17S2MZRblQU9OKoCNmNQebBdNwKxEozV";
    var PENDING_TTL_MS = 5 * 60 * 1000;

    function b64(bytes) {
        var chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
        var out = "", i;
        for (i = 0; i < bytes.length; i += 3) {
            var b1 = bytes[i], b2 = i + 1 < bytes.length ? bytes[i + 1] : -1, b3 = i + 2 < bytes.length ? bytes[i + 2] : -1;
            var e1 = b1 >> 2, e2 = ((b1 & 3) << 4) | ((b2 < 0 ? 0 : b2) >> 4);
            var e3 = b2 < 0 ? 64 : (((b2 & 15) << 2) | ((b3 < 0 ? 0 : b3) >> 6));
            var e4 = b3 < 0 ? 64 : (b3 & 63);
            out += chars.charAt(e1) + chars.charAt(e2) + (e3 === 64 ? "=" : chars.charAt(e3)) + (e4 === 64 ? "=" : chars.charAt(e4));
        }
        return out;
    }

    function utf8(str) {
        var out = [], i, c, c2, cp;
        for (i = 0; i < str.length; i++) {
            c = str.charCodeAt(i);
            if (c < 0x80) out.push(c);
            else if (c < 0x800) { out.push(0xc0 | (c >> 6), 0x80 | (c & 0x3f)); }
            else if (c >= 0xd800 && c < 0xdc00 && i + 1 < str.length) {
                c2 = str.charCodeAt(++i);
                cp = 0x10000 + ((c & 0x3ff) << 10) + (c2 & 0x3ff);
                out.push(0xf0 | (cp >> 18), 0x80 | ((cp >> 12) & 0x3f), 0x80 | ((cp >> 6) & 0x3f), 0x80 | (cp & 0x3f));
            } else { out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 0x3f), 0x80 | (c & 0x3f)); }
        }
        return out;
    }

    function note(action) {
        try { $persistentStore.write(action + " @" + new Date().toISOString(), "nawstore_upload_last"); } catch (e) {}
    }

    try {
        if (typeof $response !== "undefined" || typeof $request === "undefined" || !$request || !$request.body) return $done({});
        if (typeof $persistentStore === "undefined" || typeof $httpClient === "undefined" || typeof $httpClient.post !== "function") return $done({});

        var headers = $request.headers || {};
        var ctype = String(headers["Content-Type"] || headers["content-type"] || "").toLowerCase();
        // Skip non-image requests (captions, likes, JSON API calls).
        if (ctype.indexOf("application/json") !== -1 || ctype.indexOf("text/") === 0) { return $done({}); }

        var pending = null;
        try { pending = JSON.parse($persistentStore.read("nawstore_pending") || "null"); } catch (e) { pending = null; }
        if (!pending || typeof pending !== "object" || !pending.ts || (Date.now() - pending.ts) > PENDING_TTL_MS) {
            note("no-pending"); return $done({});
        }
        // Phase 1 handles single-image effects only; photobooth composition is deferred.
        if (pending.k !== "edit" || (!pending.e && !pending.p)) { note("skip-" + (pending.k || "?")); return $done({}); }

        var reqHeaders = {
            "Authorization": "Bearer " + APP_TOKEN,
            "Content-Type": ctype || "image/jpeg"
        };
        if (pending.e) reqHeaders["X-Naw-Effect"] = String(pending.e);
        if (pending.p) reqHeaders["X-Naw-Prompt"] = b64(utf8(String(pending.p)));

        note("sent");
        $httpClient.post({
            url: BACKEND_ORIGIN + "/v1/images/process",
            headers: reqHeaders,
            body: $request.body,
            timeout: 45
        }, function (error, response, data) {
            // Consume the pending choice either way, so a later unfiltered post is not touched.
            try { $persistentStore.write("", "nawstore_pending"); } catch (e) {}
            var status = response ? Number(response.status || response.statusCode) : 0;
            if (!error && status === 200 && data) {
                note("swapped");
                return $done({ body: data });
            }
            note("backend-" + (error ? "error" : status));
            return $done({});   // keep the original image so posting never breaks
        });
    } catch (e) {
        try { $done({}); } catch (ignored) {}
    }
})();
