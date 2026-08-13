# SSC CGL Prep Lab (Django)

Chapterwise practice + **shift intersection analysis** (topics that appear in mostly every paper).

## Run locally

```bash
cd C:\Users\leeli\ssc-cgl-pyq\web
python manage.py migrate
python manage.py load_questions
python manage.py runserver
```

- Home (intersection on top): http://127.0.0.1:8000/
- Full intersection: http://127.0.0.1:8000/intersection/

## Deploy on Vercel

See [DEPLOY_VERCEL.md](DEPLOY_VERCEL.md). Root directory = `web`.
