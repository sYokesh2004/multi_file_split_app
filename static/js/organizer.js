function chooseFolders() {
    fetch("/choose-folders", {method:"POST"})
        .then(r => r.json()).then(d => renderFolders(d.folders));
}

function renderFolders(folders) {
    document.getElementById("folder-list").innerHTML =
        folders.map(f => `
            <div>
                <label data-tooltip="Click to toggle selection">
                    <input type="checkbox" value="${f}" checked>
                    ${f}
                </label>
                <button onclick="removeFolder('${f}')" data-tooltip="Remove this folder from list">❌</button>
            </div>
        `).join("");
}

function removeFolder(path) {
    fetch("/remove-folder", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body: JSON.stringify({path})
    }).then(r=>r.json()).then(d=>renderFolders(d.folders));
}

function runOrganizer() {
    setRunning(true);

    const selected = [...document.querySelectorAll("input[type=checkbox]:checked")]
        .map(c => c.value);

    fetch("/run-organizer", {
        method: "POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({folders: selected})
    })
    .then(r => r.json())
    .then(d => {
        renderFolders(d.remaining);
        document.getElementById("progress").innerHTML =
            d.done.map(f => `✔ Organized: ${f}`).join("<br>");

        loadHistory();
        loadOperations();
        loadErrors();
        setRunning(false);
    });
}


function loadHistory() {
    fetch("/history").then(r => r.json()).then(d => {
        document.getElementById("history").innerHTML =
            d.history.map(h => `<div>🗂 ${h.folder} — ${h.time}</div>`).join("");
    });
}

function loadOperations() {
    fetch("/operations").then(r => r.json()).then(d => {
        document.getElementById("undo-list").innerHTML =
            d.operations.map(o => `
                <div>
                    ${o.folder}
                    <button onclick="undoOperation(${o.id})">Undo</button>
                </div>
            `).join("");
    });
}

function loadErrors() {
    fetch("/errors").then(r => r.json()).then(d => {
        const errorBox = document.getElementById("errors");
        if (d.errors.length === 0) {
            errorBox.innerHTML = "<div style='color: #4FC3B8;'>✔ No errors</div>";
        } else {
            errorBox.innerHTML = d.errors.map(e => 
                `<div style='color: #ef4444;'>⚠ ${e.file}<br><small>${e.error}</small></div>`
            ).join("<hr>");
        }
    });
}

function undoOperation(id) {
    fetch("/undo-operation", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body: JSON.stringify({id})
    }).then(r=>r.json()).then(_=>{
        loadOperations();
        loadHistory();
    });
}

window.onload = () => {
    setRunning(false);
    loadHistory();
    loadOperations();
    loadErrors();
};


function cancel() {
    fetch("/cancel", { method: "POST" })
        .then(r => r.json())
        .then(d => {
            document.getElementById("progress").innerHTML += "<br>⛔ Cancel requested...";
            setRunning(false);
        });
}

function setRunning(state) {
    const cancelBtn = document.getElementById("cancel-btn");
    if (cancelBtn) cancelBtn.style.display = state ? "inline-block" : "none";

    const organizeBtn = document.querySelector(".secondary");
    if (organizeBtn) organizeBtn.disabled = state;
}

