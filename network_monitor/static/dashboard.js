// ── Chart setup ──────────────────────────────────────────────────────────────

const chartDefaults = {
  color: "#e0e0e0",
  borderColor: "#0f3460",
};
Chart.defaults.color = chartDefaults.color;

// Protocol pie chart
const protocolChart = new Chart(document.getElementById("protocol-chart"), {
  type: "doughnut",
  data: {
    labels: [],
    datasets: [{
      data: [],
      backgroundColor: ["#00d4ff", "#e94560", "#00ff88", "#f5a623"],
      borderWidth: 0,
    }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { position: "right", labels: { font: { family: "monospace" } } } },
  },
});

// Bandwidth line chart (30-second sliding window)
const bandwidthChart = new Chart(document.getElementById("bandwidth-chart"), {
  type: "line",
  data: {
    labels: Array(30).fill(""),
    datasets: [{
      label: "KB/s",
      data: Array(30).fill(0),
      borderColor: "#00d4ff",
      backgroundColor: "rgba(0, 212, 255, 0.08)",
      fill: true,
      tension: 0.4,
      pointRadius: 0,
      borderWidth: 2,
    }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    scales: {
      x: { display: false },
      y: {
        beginAtZero: true,
        ticks: { font: { family: "monospace" }, callback: v => v + " KB/s" },
        grid: { color: "#0f3460" },
      },
    },
    plugins: { legend: { display: false } },
  },
});


// ── DOM helpers ──────────────────────────────────────────────────────────────

function updateStatCard(id, value) {
  document.getElementById(id).textContent = value;
}

function renderTopTalkers(talkers) {
  const el = document.getElementById("top-talkers");
  if (!talkers.length) {
    el.innerHTML = '<span class="text-muted" style="font-size:0.85rem;">No traffic yet.</span>';
    return;
  }
  el.innerHTML = talkers.map(t => `
    <div class="talker-row">
      <span class="talker-ip">${t.ip}</span>
      <span class="badge-packets">${t.packets.toLocaleString()} pkts</span>
    </div>`).join("");
}

function renderAlerts(alerts) {
  const el = document.getElementById("alerts-container");
  if (!alerts.length) {
    el.innerHTML = '<span class="text-muted" style="font-size:0.85rem;">No alerts yet.</span>';
    return;
  }
  // newest first
  el.innerHTML = [...alerts].reverse().map(a => `
    <div class="alert-item">
      <strong style="color:#e94560;">&#9888; ${a.msg}</strong><br/>
      <span class="text-muted">${a.time}</span>
    </div>`).join("");
}


// ── Polling loop ─────────────────────────────────────────────────────────────

async function fetchAndUpdate() {
  try {
    const res = await fetch("/api/stats");
    const data = await res.json();

    // stat cards
    const totalPackets = Object.values(data.protocols).reduce((a, b) => a + b, 0);
    updateStatCard("total-packets", totalPackets.toLocaleString());
    updateStatCard("bandwidth", data.bandwidth.mbps + " Mbps");
    updateStatCard("tcp-count", (data.protocols.TCP || 0).toLocaleString());
    updateStatCard("alert-count", data.alerts.length);

    // protocol chart
    protocolChart.data.labels = Object.keys(data.protocols);
    protocolChart.data.datasets[0].data = Object.values(data.protocols);
    protocolChart.update();

    // bandwidth chart — convert bytes to KB
    const bwHistory = data.bandwidth.history.map(h => Math.round(h.bps / 1024));
    bandwidthChart.data.datasets[0].data = bwHistory;
    bandwidthChart.update();

    // top talkers + alerts
    renderTopTalkers(data.top_talkers);
    renderAlerts(data.alerts);

    // last-updated timestamp
    document.getElementById("last-updated").textContent =
      "Last updated: " + new Date().toLocaleTimeString();

  } catch (err) {
    document.getElementById("last-updated").textContent = "Connection lost — retrying...";
  }
}

// Fetch immediately, then every 2 seconds
fetchAndUpdate();
setInterval(fetchAndUpdate, 2000);