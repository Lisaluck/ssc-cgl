# Deploy SSC CGL Prep Lab on Vercel

Django + SQLite (~9MB) bundled. Project folder to deploy: `web/`

## Steps

1. Install Vercel CLI (optional):
   ```bash
   npm i -g vercel
   ```

2. From `web` folder:
   ```bash
   cd C:\Users\leeli\ssc-cgl-pyq\web
   pip install -r requirements.txt
   python manage.py collectstatic --noinput
   vercel
   ```

3. Or connect GitHub repo in [vercel.com](https://vercel.com) → import → set **Root Directory** = `web`

4. Environment variables (optional):
   - `DJANGO_SECRET_KEY` = any long random string
   - `DEBUG` = `0`

## Important

- Keep `db.sqlite3` inside `web/` (already loaded with questions).
- Practice scores on Vercel are ephemeral (serverless FS is read-mostly).
- If Vercel Python limits bite, use [Railway](https://railway.app) / [Render](https://render.com) for full Django; config here still works as a starting point.

## Local check after update

```bash
python manage.py runserver
```

- Home: http://127.0.0.1:8000/  → intersection table on top  
- Full page: http://127.0.0.1:8000/intersection/
