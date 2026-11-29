import os
from flask import Flask, send_from_directory

app = Flask(__name__, static_folder=".")


@app.route("/")
def serve_lab():
    return send_from_directory(".", "index.html")


@app.route("/health")
def health_check():
    return {"status": "ok", "service": "cdh-virtual-fertilizer-lab"}, 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
