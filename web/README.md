# SSC CGL Prep Lab (Django)

Chapterwise **SSC CGL previous year questions**, analytics, and practice quiz. Currently **free**.

## Run locally

```bash
cd web
pip install -r requirements.txt
python manage.py migrate
python manage.py load_questions
python manage.py runserver
```

- Home: http://127.0.0.1:8000/
- Sitemap: http://127.0.0.1:8000/sitemap.xml

## Deploy (free, no monthly expiry)

See [DEPLOY_RENDER.md](DEPLOY_RENDER.md): **Render free web** + **Neon free Postgres**. Do not use Render Postgres (30-day expiry) or PythonAnywhere (monthly extend).

After deploy, submit sitemap in Google Search Console.
