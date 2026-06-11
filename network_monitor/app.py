from flask import Flask, jsonify, render_template
import capture
import processor

app = Flask(__name__)


@app.route("/api/stats")
def stats():
    """Returns all stats as JSON — polled by the dashboard every 2 seconds."""
    return jsonify(processor.get_stats())


@app.route("/api/protocols")
def protocols():
    """Protocol breakdown only (for quick access)."""
    return jsonify(processor.get_stats()["protocols"])


@app.route("/api/alerts")
def alerts():
    """Security alerts only."""
    return jsonify(processor.get_stats()["alerts"])



@app.route("/")
def dashboard():
    return render_template("dashboard.html")



if __name__ == "__main__":
    # Start packet capture in background before Flask begins serving
    # Run with: sudo python3 app.py
    capture.start()
    app.run(debug=False, host="0.0.0.0", port=5000) 