# YouTube upload setup (one-time)

MoneyPrinter Studio uploads with the **YouTube Data API v3** using OAuth. You set
up **one** Google Cloud project (shared by all channels); each channel then does
a one-time browser sign-in.

## 1. Create a Google Cloud project + enable the API
1. Go to <https://console.cloud.google.com/> → create a project (e.g. "MP Studio").
2. **APIs & Services → Library** → search **"YouTube Data API v3"** → **Enable**.

## 2. Configure the OAuth consent screen
1. **APIs & Services → OAuth consent screen** → User type **External** → create.
2. Fill app name + your email. Under **Test users**, add the Google account(s)
   that own the channels you'll upload to.
3. You can leave the app in **Testing** mode (no Google verification needed) as
   long as you only upload to your own test-user accounts.

## 3. Create the OAuth client (Desktop)
1. **APIs & Services → Credentials → Create credentials → OAuth client ID**.
2. Application type: **Desktop app** → Create.
3. **Download JSON** and save it as:
   `studio/client_secret.json`

## 4. Connect each channel
- In the Studio GUI: **Channels → Connect YouTube** next to the channel.
- Or from a terminal (MPT venv), once per channel/account name used in the
  `youtube_account` column:
  ```powershell
  cd <repo root>
  MoneyPrinterTurbo\.venv\Scripts\python.exe -m studio.youtube_upload authorize <account>
  ```
  A browser opens; sign in with that channel's Google account and approve.
  A token is saved to `studio/tokens/<account>.json`. Re-run only if you revoke
  access or change scopes.

## Notes & limits
- **Quota:** the API allows ~10,000 units/day per project. `videos.insert` costs
  1600 units and `thumbnails.set` 50, so ~6 uploads/day by default. All channels
  share this project quota. Request more via the Cloud console if needed.
- **Custom thumbnails** require a **verified** YouTube channel (phone
  verification). Without it, the video still uploads; only the thumbnail is
  skipped.
- **Scheduling:** a future `publish_at` uploads the video as *private* with
  `status.publishAt`; YouTube makes it public at that time. Your PC does not need
  to be running then. Without `publish_at`, the row's `privacy` (or the channel
  default) applies immediately.
- **Security:** `studio/client_secret.json` and `studio/tokens/` are secrets —
  they are git-ignored. Do not share them.
