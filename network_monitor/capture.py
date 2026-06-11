import os
os.environ["SCAPY_USE_PCAPDNET"] = "1"
import threading
from scapy.all import sniff, conf
from processor import process_packet

_sniffer_thread = None
_running = False


def _sniff_loop(iface):
    """Runs in a background thread. Calls process_packet() for every frame."""
    sniff(
        iface=iface,
        prn=process_packet,
        store=False,      
        stop_filter=lambda _: not _running,
    )


def start(iface=None):
    """Start the packet capture thread. Call this once at app startup."""
    global _sniffer_thread, _running

    if iface is None:
        iface = conf.iface

    _running = True
    _sniffer_thread = threading.Thread(
        target=_sniff_loop,
        args=(iface,),
        daemon=True,   
        name="PacketCapture",
    )
    _sniffer_thread.start()
    print(f"[capture] Sniffing on interface: {iface}")


def stop():
    """Signal the sniffer to stop (used for clean shutdown)."""
    global _running
    _running = False