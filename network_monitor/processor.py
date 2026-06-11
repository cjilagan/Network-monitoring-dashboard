import threading
import time
from collections import defaultdict


_lock = threading.Lock()

_stats = {
    "protocols":   defaultdict(int),   # {"TCP": 500, "UDP": 120, ...}
    "top_talkers": defaultdict(int),   # {"192.168.1.5": 300, ...}
    "alerts":      [],                 # [{"msg": "...", "time": ...}, ...]
    "bytes_by_second": defaultdict(int),  # {unix_timestamp: bytes}
}

# tracks recent ports per source IP for port-scan detection
_port_tracker = defaultdict(set)   # {"192.168.1.25": {80, 443, 22, ...}}
_port_tracker_time = defaultdict(float)


def process_packet(pkt):
    from scapy.all import IP, TCP, UDP, ICMP

    with _lock:
        now = int(time.time())

        # protocol counting
        if pkt.haslayer(TCP):
            _stats["protocols"]["TCP"] += 1
        elif pkt.haslayer(UDP):
            _stats["protocols"]["UDP"] += 1
        elif pkt.haslayer(ICMP):
            _stats["protocols"]["ICMP"] += 1
        else:
            _stats["protocols"]["Other"] += 1

        # top talkers (source IPs)
        if pkt.haslayer(IP):
            src = pkt[IP].src
            _stats["top_talkers"][src] += 1

            # bandwidth (bytes per second bucket)
            _stats["bytes_by_second"][now] += len(pkt)

            # port scan detection: >10 unique dst ports from same IP in 10s
            if pkt.haslayer(TCP):
                last_seen = _port_tracker_time[src]
                if now - last_seen > 10:
                    _port_tracker[src].clear()
                    _port_tracker_time[src] = now
                _port_tracker[src].add(pkt[TCP].dport)
                if len(_port_tracker[src]) > 10:
                    alert = {
                        "msg": f"Possible port scan from {src}",
                        "src": src,
                        "time": time.strftime("%H:%M:%S"),
                    }
                    # avoid duplicate alerts
                    if not any(a["src"] == src for a in _stats["alerts"]):
                        _stats["alerts"].append(alert)
                    _port_tracker[src].clear()  # reset after alerting

        # keep bytes_by_second tidy — only last 60 seconds
        cutoff = now - 60
        for ts in list(_stats["bytes_by_second"].keys()):
            if ts < cutoff:
                del _stats["bytes_by_second"][ts]

        # keep alerts list short
        _stats["alerts"] = _stats["alerts"][-20:]


# ── called by Flask routes to read a snapshot ───────────────────────────────
def get_stats():
    with _lock:
        now = int(time.time())

        # top 5 talkers sorted by packet count
        top5 = sorted(_stats["top_talkers"].items(), key=lambda x: x[1], reverse=True)[:5]

        # current bandwidth: average bytes/s over last 5 seconds
        recent_bytes = sum(
            _stats["bytes_by_second"].get(now - i, 0) for i in range(1, 6)
        )
        bps = recent_bytes / 5  # bytes per second
        mbps = round((bps * 8) / 1_000_000, 2)  # megabits per second

        # bandwidth history for chart (last 30 seconds)
        history = [
            {"t": now - i, "bps": _stats["bytes_by_second"].get(now - i, 0)}
            for i in range(29, -1, -1)
        ]

        return {
            "protocols":  dict(_stats["protocols"]),
            "top_talkers": [{"ip": ip, "packets": n} for ip, n in top5],
            "alerts":     list(_stats["alerts"]),
            "bandwidth":  {"mbps": mbps, "history": history},
        }