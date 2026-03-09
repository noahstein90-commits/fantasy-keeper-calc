# Exact steps to put your keeper app on the internet (GitHub + Render)

You’ll create two free accounts (GitHub, then Render), upload your project once, then click through Render to get a live URL. No coding.

---

## Part 1: GitHub (put your project online so Render can use it)

### 1. Create a GitHub account

1. Go to **https://github.com**
2. Click **Sign up** (top right).
3. Enter **Email**, **Password**, **Username** (e.g. `yourname`).
4. Click **Create account**.
5. Complete the verification (email or captcha) if asked.
6. You can skip “What do you plan to use GitHub for?” or pick “Personal use” and continue.

### 2. Create a new repository

1. You should be on your GitHub home. Click the **+** (top right) → **New repository**.
2. **Repository name:** type `fantasy-keeper-calc` (or any name you like).
3. Leave **Public** selected.
4. **Do not** check “Add a README” (you already have files).
5. Click **Create repository**.

### 3. Upload your project folder

1. On the new repo page, click **“uploading an existing file”** (the link in the “quick setup” box).
2. Drag and drop your **entire** `fantasy-keeper-calc` folder from your Mac (or click **choose your files** and select everything inside the folder).
   - Include: `app.py`, `roster_keepers.py`, `keeper_rules.py`, `requirements.txt`, `Procfile`, the `data` folder (with all CSVs), etc.
   - You can skip: `__pycache__`, `.DS_Store`, `*.pyc`, and the virtual environment folder if you have one (e.g. `venv`).
3. Scroll down to **Commit changes**.
4. In the first box you can leave the message as “Add files” or type “Initial upload”.
5. Click **Commit changes**.

Your project is now on GitHub.

---

## Part 2: Render (turn the repo into a live website)

### 4. Create a Render account

1. Go to **https://render.com**
2. Click **Get Started for Free**.
3. Choose **Sign up with GitHub**.
4. If asked, authorize Render to access your GitHub account (Authorize Render / Authorize application).
5. You may be asked to create a Render account with email; fill it and continue.

### 5. Create a Web Service (your live app)

1. From the Render **Dashboard**, click **New +** (top right) → **Web Service**.
2. Under **Connect a repository**, find **fantasy-keeper-calc** (or the name you used). Click **Connect** next to it.
   - If you don’t see it, click **Configure account** and allow access to the repo or the whole account, then try again.
3. After it’s connected, you’ll see a form. Use these exactly:
   - **Name:** `fantasy-keeper-calc` (or any name; this becomes part of the URL).
   - **Region:** pick the closest (e.g. Oregon).
   - **Branch:** `main` (or `master` if that’s what your repo uses).
   - **Root Directory:** leave **blank**.
   - **Runtime:** **Python 3**.
   - **Build Command:** type: `pip install -r requirements.txt`
   - **Start Command:** type: `gunicorn app:app --bind 0.0.0.0:$PORT`
4. Leave **Instance type** as **Free**.
5. Click **Create Web Service**.

### 6. Wait for the first deploy

1. Render will build and then start your app (usually 1–3 minutes).
2. Watch the **Logs** on the same page; wait until you see something like “Your service is live at …” or the build log stops with a success.
3. At the top of the page you’ll see a URL, e.g. **https://fantasy-keeper-calc-xxxx.onrender.com**. Click it to open your site.

### 7. Share the URL

- Copy that **https://…onrender.com** link and send it to your league. That’s your keeper app on the internet.

---

## Quick reference

| Step | Where | Action |
|------|--------|--------|
| 1 | github.com | Sign up |
| 2 | GitHub | New repository → name it → Create repository |
| 3 | GitHub repo | “uploading an existing file” → drag `fantasy-keeper-calc` → Commit changes |
| 4 | render.com | Get Started → Sign up with GitHub |
| 5 | Render | New + → Web Service → Connect `fantasy-keeper-calc` |
| 6 | Render form | Build: `pip install -r requirements.txt` / Start: `gunicorn app:app --bind 0.0.0.0:$PORT` → Create Web Service |
| 7 | Render | Copy the live URL and share it |

---

## If something doesn’t match

- **No “uploading an existing file”:** You’re on the repo’s main page; scroll to the “quick setup” section and use the link that says **uploading an existing file**.
- **Render says “Build failed”:** Check the Logs. Usually it’s a typo in Build or Start command; copy them exactly from step 5.
- **“Application failed to respond”:** Wait 1–2 minutes and refresh; on the free tier the app can take a moment to wake up.

---

## Updating the site later

1. Edit your project on your Mac (e.g. add players, change data).
2. On GitHub: open your repo → **Add file** → **Upload files** → drag the changed files (or the whole folder again) → **Commit changes**.
3. Render will automatically redeploy; give it 1–2 minutes, then refresh the URL.

That’s the full click-by-click path from no accounts to a live website.
