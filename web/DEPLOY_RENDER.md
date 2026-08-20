Same steps as the root file **DEPLOY.md**.

Open that file in the repo: `DEPLOY.md`

Short version:

1. Ask me in chat: **push kar do** (GitHub).
2. Create free DB at https://neon.tech — copy `DATABASE_URL`.
3. Deploy on https://render.com from GitHub repo `Lisaluck/ssc-cgl`.
4. Root directory `web`. Use env vars from `DEPLOY.md`.
5. Do **not** use Render Postgres. Use Neon.

Build loads questions from `web/seed/questions.sqlite` automatically.
