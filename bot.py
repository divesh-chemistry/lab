import os
from flask import Flask, send_from_directory

app = Flask(__name__, static_folder=".")


@app.route("/")
def serve_fertilizer_lab():
    return send_from_directory(".", "index.html")


@app.route("/pesticide")
@app.route("/pesticide.html")
def serve_pesticide_lab():
    return send_from_directory(".", "pesticide.html")


@app.route("/<path:filename>")
def serve_static(filename):
    if os.path.isfile(filename):
        return send_from_directory(".", filename)
    return send_from_directory(".", "index.html")


@app.route("/health")
def health_check():
    return {"status": "ok", "service": "cdh-virtual-lab"}, 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
