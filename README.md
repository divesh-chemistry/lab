# 360° CDH Virtual Fertilizer Formulation & Chemistry Lab

An interactive 360° virtual laboratory for fertilizer formulation, chemical formula search, switchable laboratory glassware, and live exothermic/endothermic reaction thermodynamics.

## Files Included
* `index.html`: Standalone 360° canvas simulation and CDH reagent database
* `bot.py`: Flask server serving `index.html` and `/health`
* `app.py`: Entry point importing `app` from `bot.py` for `gunicorn app:app` compatibility
* `requirements.txt`: Python dependencies (`flask`, `gunicorn`)

## Deploying on Render
1. Push all files to the root of your GitHub repository (`divesh-chemistry/lab`).
2. Create a **Web Service** on Render connected to the repository.
3. Set **Build Command** to `pip install -r requirements.txt`.
4. Set **Start Command** to `gunicorn bot:app --bind 0.0.0.0:$PORT` (or `gunicorn app:app --bind 0.0.0.0:$PORT`).
