# Vercel Setup

This package now uses a single Vercel FastAPI backend:

- `/api/status`
- `/api/prepare`
- `/api/download`

Deploy the full project folder to Vercel. The backend should show connected because Vercel will run `app.py` as a Python Function.

## Upload Files

Upload the contents of this package, including:

```text
api/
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
