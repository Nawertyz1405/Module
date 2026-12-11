/* NawStore Locket — apply-on-send via postMomentV2 rewrite (Plan C).
 *
 * How Locket really works (confirmed on device): AI/fortune filters route through
 * generateFilteredImage, which Locket's own server rejects for non-subscribers, so
 * Locket aborts before uploading. A NORMAL send instead:
 *   1. PUTs the photo to Firebase Storage (bucket locket-img, resumable upload), then
 *   2. POSTs api.locketcamera.com/postMomentV2 with { thumbnail_url, md5, ... }.
 * The thumbnail_url is what friends' apps display. We cannot cleanly swap the bytes
 * mid-resumable-upload (size/offset/integrity), so instead, at postMomentV2 we send
 * the already-uploaded photo to the backend, which returns a filtered copy it hosts,
 * and we rewrite thumbnail_url (and md5) to that copy. Friends then see the filtered
 * photo. Nothing to guess about the filtered-preview contract.
 *
 * Selection: the user taps a NawStore effect in Locket; nawstore-ai-client.js records
 * it (nawstore_pending). The generateFilteredImage error dialog is cosmetic — the
 * choice is remembered. The user then sends a normal photo and this applies it.
 *
 * Safety / correctness:
 *  - Acts ONLY on postMomentV2 and ONLY when a fresh single-image pending exists;
 *    otherwise the moment passes through untouched (ordinary posts are never altered).
 *  - The pending choice is consumed after one post.
 *  - On any backend error the original moment is posted unchanged (posting never breaks).
 *  - No photo, token or personal value is stored; only a short status note.
 */
(function () {
    var BACKEND_ORIGIN = "https://naw-locket-photobooth.onrender.com";
    var APP_TOKEN = "17S2MZRblQU9OKoCNmNQebBdNwKxEozV";
    var PENDING_TTL_MS = 15 * 60 * 1000;

    function note(action) {
        try { $persistentStore.write(action + " @" + new Date().toISOString(), "nawstore_upload_last"); } catch (e) {}
    }
    function finish(obj) { try { return $done(obj); } catch (e) {} }

    try {
        if (typeof $response !== "undefined" || typeof $request === "undefined" || !$request || !$request.body) return finish({});
        if (typeof $persistentStore === "undefined" || typeof $httpClient === "undefined" || typeof $httpClient.post !== "function") return finish({});

        var raw = $request.body;
        if (typeof raw !== "string" || raw.charAt(0) !== "{") { note("skip-nonjson"); return finish({}); }

        var body;
        try { body = JSON.parse(raw); } catch (e) { note("skip-parse"); return finish({}); }
        if (!body || typeof body !== "object") { note("skip-shape"); return finish({}); }

        // postMomentV2 is a Firebase callable: the real payload is under body.data.
        var box = (body.data && typeof body.data === "object") ? body.data : body;

        // Only still-photo moments carry a replaceable thumbnail_url. Skip videos.
        var original = box.thumbnail_url;
        var scheme = (typeof original === "string" && original.indexOf("://") !== -1) ? original.split("://")[0].slice(0, 8) : (typeof original === "string" ? "rel" : "none");
        if (box.video_url) { note("skip-video sch=" + scheme); return finish({}); }
        if (typeof original !== "string" || !/^https:\/\//i.test(original)) {
            note("skip-url sch=" + scheme + " tl=" + (typeof body.thumbnail_url === "string" ? 1 : 0) + " dtl=" + (box !== body && typeof box.thumbnail_url === "string" ? 1 : 0));
            return finish({});
        }

        var pending = null;
        try { pending = JSON.parse($persistentStore.read("nawstore_pending") || "null"); } catch (e) { pending = null; }
        if (!pending || typeof pending !== "object" || !pending.ts || (Date.now() - pending.ts) > PENDING_TTL_MS) {
            note("no-pending"); return finish({});
        }
        if (pending.k !== "edit" || (!pending.e && !pending.p)) { note("skip-" + (pending.k || "?")); return finish({}); }

        var payload = { imageUrl: String(original).slice(0, 4096) };
        if (pending.e) payload.effectId = String(pending.e).slice(0, 100);
        // /v1/images/edit requires a non-empty prompt; for local effects it is ignored.
        payload.prompt = (pending.p ? String(pending.p) : (pending.e ? String(pending.e) : "apply filter")).slice(0, 4000);

        note("sent");
        $httpClient.post({
            url: BACKEND_ORIGIN + "/v1/images/edit",
            headers: { "Authorization": "Bearer " + APP_TOKEN, "Content-Type": "application/json" },
            body: JSON.stringify(payload),
            timeout: 55
        }, function (error, response, data) {
            // Consume the pending choice either way, so a later unfiltered post is not touched.
            try { $persistentStore.write("", "nawstore_pending"); } catch (e) {}
            var status = response ? Number(response.status || response.statusCode) : 0;
            if (error || status !== 200 || !data) { note("backend-" + (error ? "error" : status)); return finish({}); }
            var res;
            try { res = JSON.parse(data); } catch (e) { note("backend-badjson"); return finish({}); }
            if (!res || typeof res.outputUrl !== "string" || !/^https:\/\//i.test(res.outputUrl)) {
                note("backend-nourl"); return finish({});
            }
            box.thumbnail_url = res.outputUrl;
            if (typeof res.md5 === "string" && res.md5) box.md5 = res.md5;  // keep moment integrity field in step
            note("swapped");
            return finish({ body: JSON.stringify(body) });
        });
    } catch (e) {
        finish({});
    }
})();
