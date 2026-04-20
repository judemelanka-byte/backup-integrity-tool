// RUN BACKUP TEST
async function runTest() {
    try {
        const res = await fetch("http://127.0.0.1:8000/test-backup");
        const data = await res.json();

        const status = document.getElementById("status");
        const logs = document.getElementById("logs");

        status.innerText = data.status;

        if (data.status === "PASS") {
            status.style.color = "lightgreen";
        } else {
            status.style.color = "red";
        }

        // SHOW FILE HASHES
        if (data.files) {
            let output = "🔐 File Integrity (SHA256)\n\n";

            data.files.forEach(file => {
                output += file.name + " → " + file.hash + "\n";
            });

            logs.innerText = output;
        }

    } catch (err) {
        console.error(err);
        alert("Error connecting to backend");
    }
}


// LOAD LOGS
async function loadLogs() {
    try {
        const res = await fetch("http://127.0.0.1:8000/logs");
        const data = await res.json();

        let output = "📜 System Logs\n\n";

        data.logs.forEach(line => {
            output += line;
        });

        document.getElementById("logs").innerText = output;

    } catch (err) {
        console.error(err);
        alert("Failed to load logs");
    }
}