const consoleBox = document.getElementById("console");

window.appendConsole = function (msg) {
    consoleBox.textContent += msg + "\n";
    consoleBox.scrollTop = consoleBox.scrollHeight;
};

function clearLog() {
    consoleBox.textContent = "";
}

window.appendConsole = log;


function log(msg) {
    consoleBox.textContent += msg + "\n";
    consoleBox.scrollTop = consoleBox.scrollHeight;
}

function clearLog() {
    consoleBox.textContent = "";
}


document.getElementById("runSelected").onclick = async () => {

    clearLog();

    const projects = await getTableProjects();

    await pywebview.api.run_pipeline(projects);
};



window.appendConsole = log;

// ======================
// CONFIG
// ======================
async function loadConfig() {
    const cfg = await pywebview.api.get_config();

    document.getElementById("scanFolder").value = cfg.ROOT_FOLDER;
    document.getElementById("rcExe").value = cfg.RC_EXE;
    document.getElementById("blenderExe").value = cfg.Blender_EXE;

    document.getElementById("targetPolys").value = cfg.TARGET_POLYS;
    document.getElementById("offset").value = cfg.offset;
    document.getElementById("format").value = cfg.EXPORT_FORMAT;

    log("Config geladen");
}

// ======================
// PROJECTS TABLE
// ======================
async function loadProjects() {
    try {
        const projects = await pywebview.api.get_projects();

        console.log("Projects:", projects);

        const tbody = document.querySelector("#projectTable tbody");
        tbody.innerHTML = "";

        projects.forEach(p => {
            const row = tbody.insertRow();

            row.innerHTML = `
                <td><input type="checkbox" class="run" checked></td>
                <td>${p.name}</td>
                <td><input type="checkbox" class="scan" ${!p.scan ? "checked" : ""}></td>
                <td><input type="checkbox" class="blend" ${!p.blender ? "checked" : ""}></td>
                <td><input type="checkbox" class="reproject" ${!p.reproject ? "checked" : ""}></td>
                <td>${p.done ? "✅" : "⏳"}</td>
            `;
        });

    } catch (err) {
        console.error("Error loading projects:", err);
        log("Fehler beim Laden der Projekte");
    }
}

async function getTableProjects() {
    const rows = document.querySelectorAll("#projectTable tbody tr");

    return Array.from(rows).map(row => {
        const tds = row.querySelectorAll("td");

        return {
            name: tds[1].innerText,
            enabled: tds[0].querySelector("input").checked,
            reconstruction: tds[2].querySelector("input").checked,
            blender: tds[3].querySelector("input").checked,
            reprojection: tds[4].querySelector("input").checked
        };
    });
}


// ======================
// INIT (IMPORTANT)
// ======================
window.addEventListener("pywebviewready", async () => {
    await loadConfig();
    await loadProjects();
});

// ======================
// SAVE CONFIG
// ======================
document.getElementById("saveSettings").onclick = async () => {

    const data = {
        ROOT_FOLDER: document.getElementById("scanFolder").value,
        RC_EXE: document.getElementById("rcExe").value,
        Blender_EXE: document.getElementById("blenderExe").value,
        TARGET_POLYS: Number(document.getElementById("targetPolys").value),
        offset: Number(document.getElementById("offset").value),
        EXPORT_FORMAT: document.getElementById("format").value,
        surface_type: "Auto",
        SCRIPT: "scr/blender_Script.py"
    };

    await pywebview.api.save_config(data);

    log("Config gespeichert");
};

// ======================
// PIPELINE (SELECTED)
// ======================
document.getElementById("runSelected").onclick = async () => {

    

    const projects = await getTableProjects();

    console.log("Sending:", projects);

    await pywebview.api.run_pipeline(projects);

    log("Pipeline gestartet");
};

// ======================
// PIPELINE (FULL)
// ======================
document.getElementById("runAll").onclick = async () => {

    
    const projects = await pywebview.api.get_projects();

    const mapped = projects.map(p => ({
        name: p.name,
        enabled: true,
        reconstruction: true,
        blender: true,
        reprojection: true
    }));

    await pywebview.api.run_pipeline(mapped);

    log("Full Pipeline gestartet");
};

// ======================
// RESET STATE
// ======================
document.getElementById("resetState").onclick = async () => {

    await pywebview.api.reset_state();

    log("State zurückgesetzt");

    await loadProjects();
};

