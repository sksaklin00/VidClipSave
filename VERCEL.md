# Vercel Setup

This package now uses a single Vercel FastAPI backend:

- `/api/status`
- `/api/prepare`
- `/api/download`

Deploy the full project folder to Vercel. The backend should show connected because Vercel will run `app.py` as a Python Function.

## Upload Files

Upload the contents of this package, including:

```text
app.py
index.html
styles.css
app.js
requirements.txt
vercel.json
```

## Test After Deploy

```text
https://YOUR-VERCEL-SITE.vercel.app/api/status
```

It should return:

```json
{"ok":true,"backend":"connected","platform":"vercel-fastapi","ytdlp":true}
```

## Important Limits

- Vercel serverless has execution time and file-size limits.
- Small public videos and direct MP4 links should work best.
- Large videos, private/login-required links, or links requiring cookies can fail.
- Vercel usually does not provide system `ffmpeg`, so the API chooses single-file formats where possible.

## YouTube Bot / Sign-In Error Fix

If YouTube says:

```text
Sign in to confirm you're not a bot
```

then the Vercel server IP is being challenged by YouTube. Add cookies:

1. Export your own YouTube cookies as Netscape `cookies.txt`.
2. Convert it to Base64.
3. In Vercel, open:

```text
Project Settings > Environment Variables
```

4. Add:

```text
YTDLP_COOKIES_B64=<base64 cookies.txt content>
```

5. Redeploy.

Keep cookies private. Do not put cookies in code or share them publicly.
