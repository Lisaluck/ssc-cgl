# Site live kaise karo (kam clicks)

Tumhe 3 free accounts chahiye. Code type nahi karna. Sirf copy-paste.

Pehle yeh code **GitHub pe hona chahiye**. Abhi laptop pe naya kaam (papers, CA) commit/push nahi hua. Mujhe chat mein likho: **push kar do** — main GitHub pe bhej dunga. Uske baad yeh steps.

---

## 1) Neon (database) — 2 minute

1. Chrome mein kholo: https://neon.tech
2. Sign up (Google se kar lo)
3. **Create project** → name: `ssc-cgl`
4. **Connection string** / **DATABASE_URL** copy karo  
   `postgresql://...` wali lambi line. Save in Notepad.

Neon free hai. Month ke baad expire nahi hota.

---

## 2) Render (website) — 5 minute

1. Kholo: https://render.com → Sign up (GitHub se)
2. **New** → **Blueprint**  
   (agar Blueprint na dikhe: **New** → **Web Service** → GitHub repo `ssc-cgl` select)
3. Repo choose: **Lisaluck/ssc-cgl**
4. Render `render.yaml` padh lega. Service name: `ssc-cgl-prep`

Agar **Web Service** se banao (Blueprint nahi), yeh fill karo:

| Box | Paste this |
|---|---|
| Root Directory | `web` |
| Build Command | `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate --noinput && python manage.py load_questions` |
| Start Command | `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT` |
| Instance | **Free** |

### Environment (Add)

| Key | Value |
|---|---|
| `DEBUG` | `0` |
| `DJANGO_SECRET_KEY` | koi lambi random line (example: `leelima-ssc-cgl-change-this-12345`) |
| `DATABASE_URL` | Neon se copy ki hui line |
| `ALLOWED_HOSTS` | `.onrender.com` |
| `CSRF_TRUSTED_ORIGINS` | `https://*.onrender.com` |

Baaki (UPI, Gmail) **abhi skip**. Site phir bhi chalegi.

**Create Web Service** dabao. 5–10 min wait. Log mein `Loaded .... questions` dikhe toh theek.

URL milegi jaise: `https://ssc-cgl-prep.onrender.com`

---

## 3) Last 1 setting

Render → Environment → Add:

| Key | Value |
|---|---|
| `SITE_URL` | `https://ssc-cgl-prep.onrender.com` (jo URL mili, wahi) |

Save → Render khud dubara deploy karega.

Phone pe woh URL kholo. Pehli baar 30–60 sec lag sakti hai (free plan so jata hai).

---

## Mat karna

- Render ka **Postgres** mat lena (30 din mein khatam). Neon use karo.
- Vercel is Django ke liye mat lo.

---

## Phas gaye toh

Mujhe chat mein bhejo:

1. Render logs ka last 20 lines
2. Site URL

Main dekh lunga.
