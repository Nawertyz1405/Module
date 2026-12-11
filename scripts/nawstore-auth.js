/*
 * NawStore: runs on the redirected generateFilteredImage POST to the NawStore backend
 * (after nawstore-ai-client.js answered Locket with a 307). Mirrors the working
 * reference's ptb_307_auth.js: drop the Locket login (Authorization / cookies) so it never
 * reaches the backend, keep every other header so the body is replayed intact.
 * The backend authenticates with the ?k= gate in the URL. Logs nothing.
 */
(function () {
    try {
        var url = String((typeof $request !== "undefined" && $request && $request.url) || "");
        if (!/^https:\/\/naw-locket-photobooth\.onrender\.com\/generateFilteredImage(?:\?.*)?$/.test(url)) {
            $done({});
            return;
        }
        var old = ($request && $request.headers) || {};
        var headers = {};
        Object.keys(old).forEach(function (name) {
            if (!/^(authorization|proxy-authorization|cookie|host)$/i.test(name)) headers[name] = old[name];
        });
        headers["X-NawStore"] = "1";
        $done({ headers: headers });
    } catch (e) {
        $done({});
    }
})();
