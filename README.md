# Phone2Clip

**Copy on your iPhone, press Ctrl+V on your Windows PC.**

Phone2Clip sends what you copy or share on your phone (images, screenshots, text, files, videos) straight onto your Windows clipboard. There's no app to open on the PC and no cable or cloud drive. You don't have to be on the same Wi-Fi either.

```
iPhone                               Windows PC
──────                               ──────────
copy an image  ──┐
or Share → "To   ├──  HTTPS  ──▶  Phone2Clip  ──▶  clipboard  ──▶  Ctrl+V
 Laptop"         ┘   (secret key)  (background)
double-tap the back of the phone
```

## When to use it

- You took a **screenshot or photo** on your phone and want it in a document, chat, email or design tool on your PC *right now*.
- You copied **text** on your phone (an address, a code, a message) and want to paste it on the PC.
- You want to move a **video, PDF or other file** from phone to PC without AirDrop, which Windows doesn't have.
- Your phone and PC are on **different networks**: PC on home Wi-Fi, phone on mobile data, or the PC on your phone's hotspot.

**It's not for:** syncing in the other direction (PC → phone), or bulk photo backups. Use iCloud or Google Photos for those.

## What happens when you send something

| You send | On the PC, Ctrl+V pastes |
|---|---|
| Copied text | the text |
| Image or screenshot (PNG, JPEG, HEIC, …) | the image |
| Video, PDF, any file | the file. Paste into File Explorer, Telegram, WhatsApp, Slack, email, … |
| Several items in a row | all of them together, as files |

Everything except text is also saved in `Pictures\FromPhone`. Press **Win+V** on the PC to see your clipboard history: text and images, but not files. If Win+V is empty, turn it on in *Settings → System → Clipboard → Clipboard history*.

## Requirements

- Windows 10 or 11.
- [Python 3.10+](https://www.python.org/downloads/). Tick *"Add python.exe to PATH"* when installing.
- An iPhone with the Shortcuts app. Any other phone can use the web page instead; see [Android and other phones](#android-and-other-phones).
- **Optional but recommended:** [Tailscale](https://tailscale.com/download) (free) on the PC, so it works from anywhere. You do **not** need Tailscale running on the phone.

## 1. Install on the PC (2 minutes)

1. Download this repository (**Code → Download ZIP**) and unzip it somewhere permanent, e.g. `C:\Users\<you>\phone2clip`. The background task runs from this folder, so don't leave it in Downloads.
2. *(For "works from anywhere")* Install Tailscale on the PC and sign in. The first time, Funnel may print a link asking you to enable it for your account: open it, approve, and run the installer again.
3. Open PowerShell in the folder and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

The installer:
- installs the two Python packages it needs (Pillow and pillow-heif),
- creates a random secret key,
- registers a background task that starts at login and after unlocking,
- publishes the receiver at `https://<your-pc>.<tailnet>.ts.net/p2c` with Tailscale Funnel,
- and opens a **setup page with QR codes**. Keep that page private, because it contains your key.

No Tailscale? Run `install.ps1 -LanOnly`. Then it only works while the phone is on the **same network** as the PC, for example the same Wi-Fi or the PC on the phone's hotspot. Allow Python through the firewall if Windows asks.

## 2. Set up the iPhone Shortcut (3 minutes)

1. **Copy your URL.** Scan **QR 1** on the setup page with the iPhone Camera and open it. Tap Safari's address bar, select all, **Copy**.
2. Open **Shortcuts** → **+** → name it **To Laptop**.
3. Tap the **ⓘ** (info) button → turn on **Show in Share Sheet**. In the top block, set:
   - *Receive* **Any** input *from* **Share Sheet**
   - *If there's no input:* **Get Clipboard**
4. Add these actions:
   1. **Repeat with Each**, item in **Shortcut Input**
   2. *(inside the Repeat)* **Get Contents of URL**
      - URL: paste the link you copied, then at the very end (after `name=`) insert the variable **Repeat Item → Name**
      - Tap **Show More**: Method **POST**, Request Body **File**, File **Repeat Item**
   3. *(inside the Repeat)* **Show Notification**, text: the **Contents of URL** variable
   4. **End Repeat**
5. **One-gesture trigger:** Settings → Accessibility → Touch → **Back Tap** → **Double Tap** → **To Laptop**.

The finished shortcut is:

```
Receive Any from Share Sheet · If there's no input: Get Clipboard
Repeat with each item in Shortcut Input
    Get Contents of URL  (POST, File = Repeat Item)
    Show Notification    (Contents of URL)
End Repeat
```

Don't add "Convert to PNG". It makes photos several times bigger and breaks text and video. The PC handles every format itself.

## 3. Use it

| To send… | Do this on the phone | Then on the PC |
|---|---|---|
| Something you copied (image or text) | **Double-tap the back** of the phone | Ctrl+V |
| Photos or videos | Photos → select → **Share → To Laptop** | Ctrl+V |
| A file | Files app → **Share → To Laptop** | Ctrl+V in Explorer or a chat |

The notification tells you exactly what arrived:

| Notification | Meaning |
|---|---|
| `Text copied (42 chars)` / `Image on clipboard (512 KB)` | Done. Press Ctrl+V. |
| `3 items ready to paste together` | Several items: paste them in Explorer or a chat app. |
| `Wrong key` | The key in the Shortcut URL is wrong or cut off. Copy it again from QR 1. |
| `Phone sent an empty item` | iOS sent nothing for that item. Try sharing it again. |
| Error page or `Bad Gateway` | The URL is missing `/p2c`, or the PC is off or asleep. |
| No notification at all | The Shortcut got no input. Check the top block from step 2.3. |

## Optional: faster photo uploads

When iOS shares a photo with a Shortcut, it sends a full-quality JPEG, often 7–8 MB. On a slow connection that takes 30 seconds or more. To send a smaller file with no visible quality loss, add this inside the Repeat, above **Get Contents of URL**:

```
Get Type of Repeat Item
If Type contains "Image"
    Convert Image  Repeat Item → HEIF, Quality 90%
    Set Variable   Item = Converted Image
Otherwise
    Set Variable   Item = Repeat Item
End If
```

…and set **Get Contents of URL → File** to **Item**. Photos become about 2 MB and keep their quality, while videos, files and text are untouched.

## Works from anywhere: how and how safe

- **Tailscale Funnel** gives your PC a public HTTPS address such as `https://my-pc.tail1234.ts.net`. Phone2Clip only adds the path `/p2c`, and anything you already serve at other paths is left alone.
- **Every request needs the secret key.** Without it, the server just answers "not found". The key is 22 random characters, far too many to guess.
- **It only receives.** Nothing on your PC can be read or downloaded through it.
- **If someone got your key,** they could put junk on your clipboard or into `Pictures\FromPhone`. To stop that, rotate the key: `install.ps1 -NewKey`, then re-copy the URL into the Shortcut.
- If you'd rather not be on the public internet at all, use `-LanOnly`. Or keep the **Tailscale app on the phone always on**: *VPN On Demand* in the iOS app. Then use the private `http://<pc>:8765` address.

## Battery and performance

- **PC:** the server sits idle at **0% CPU** and about 30–45 MB of RAM. It only works for the moment something arrives. It won't keep the PC awake, so if the PC is asleep, sending fails until it wakes.
- **Phone:** nothing runs in the background. The Shortcut only runs when you trigger it.
- **Speed:** text arrives instantly. Images take as long as the upload does, around 1–2 s per MB through Funnel.

## Android and other phones

Open **QR 2** (the web page) in any phone browser and add it to your Home Screen. You can pick photos, videos or files, or paste text and images into the box. On Android you can also make a one-tap shortcut with an app like *HTTP Shortcuts*. Set it to POST the shared file to the same URL as the iPhone Shortcut.

## Troubleshooting

- **Nothing arrives:** check that the task is running (`Get-ScheduledTask Phone2Clip`) and look at `log.txt` in the install folder. It records every request, with the key masked.
- **The PC was asleep:** the task restarts the receiver on unlock. Just send again.
- **HEIC photos open as files instead of images:** run `pip install pillow-heif` again.
- **Viewing `.heic` files in Windows Photos:** install *HEIF Image Extensions* from the Microsoft Store. Pasting works without it.

## Uninstall

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
```

This removes the background task and the Funnel path. Files in `Pictures\FromPhone` are kept.

## Files

| File | Purpose |
|---|---|
| `phone2clip.py` | The receiver: a small HTTP server that writes to the Windows clipboard |
| `install.ps1` | Installs dependencies, the key, the background task and Funnel, and makes the QR setup page |
| `uninstall.ps1` | Removes the task and the Funnel path |
| `token.txt`, `setup.html`, `log.txt` | Created on your PC. Private; never committed |

## License

MIT
