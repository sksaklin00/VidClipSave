# ClipSave Video Downloader

Run locally:

```powershell
python -m pip install --user -r requirements.txt
python server.py
```

Open on this computer:

```text
http://localhost:4174/
```

Open on a phone on the same Wi-Fi:

```text
http://YOUR-COMPUTER-IP:4174/
```

For this machine right now, the Wi-Fi URL is:

```text
http://192.168.31.197:4174/
```

If the phone cannot open it, allow Python through Windows Firewall for private networks.

Public deployment:

- For a permanent public URL, see `DEPLOY.md`.
- For Vercel drag-drop frontend hosting, see `VERCEL.md`.
- Docker deployment is supported with the included `Dockerfile`.
- Render deployment is supported with `render.yaml`.
- Use the app only for your own videos, public direct media, or content you have permission to download.
