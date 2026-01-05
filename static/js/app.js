function quitApp() {
    // Stop the local server/EXE. Closing the browser tab alone won't stop Flask.
    try {
        document.body.innerHTML = `
            <div class="panel" style="max-width:520px;margin:120px auto 0;">
                <h2>Shutting down…</h2>
                <div style="margin-top:10px;line-height:1.6;">
                    FilesNest is closing now. You can close this tab.
                </div>
            </div>
        `;
    } catch (_) {
        // ignore
    }

    fetch("/shutdown", { method: "POST", keepalive: true })
        .catch(() => {})
        .finally(() => {
            // Give the shutdown request a moment to reach the server.
            setTimeout(() => {
                // Browsers may block closing tabs not opened by script.
                try {
                    window.open("", "_self");
                    window.close();
                } catch (_) {
                    // ignore
                }
                // At least move away from the app page.
                try {
                    window.location.href = "about:blank";
                } catch (_) {
                    // ignore
                }
            }, 300);
        });
}
