# Phone2Clip

**Copy on your iPhone, press Ctrl+V on your Windows PC. And back the other way.**

Phone2Clip sends what you copy or share on your phone (images, screenshots, text, files, videos) straight onto your Windows clipboard. There's no app to open on the PC and no cable or cloud drive, and your phone and PC don't need to be on the same Wi-Fi.

<p align="center"><img src="docs/09-notification.png" width="360" alt="iPhone notifications: Image on clipboard, Text copied"></p>

## When to use it

- You took a **screenshot or photo** on your phone and need it in a document, chat, email or design tool on your PC *right now*.
- You copied **text** on your phone (an address, a code, a message) and want to paste it on your PC.
- You want to move a **video, PDF or other file** from phone to PC. Windows has no AirDrop.
- It works even when your phone is on **mobile data** and your PC is on **home Wi-Fi**.

- **The other way too:** copy something on the PC, triple-tap the back of your iPhone, and paste it on the phone. See [PC → phone](#pc--phone-from-laptop).

**Not for:** backing up your whole photo library. Use iCloud or Google Photos for that.

---

## Before you start (5 minutes, one time)

You need three things. If you already have them, skip ahead.

| What | Why | How to get it |
|---|---|---|
| **A Windows 10 or 11 PC** | It receives the items | – |
| **Python** (free) | Phone2Clip is written in Python | Download from [python.org/downloads](https://www.python.org/downloads/) and run it. On the first screen, **tick "Add python.exe to PATH"**, then click *Install Now*. |
| **Tailscale** (free) | Lets your phone reach your PC from any network, without a VPN on the phone | Download from [tailscale.com/download](https://tailscale.com/download), install it on the **PC only**, and sign in with Google, Microsoft or Apple. |

> Don't want Tailscale? You can skip it. Phone2Clip then only works while the phone and PC are on the **same Wi-Fi** (or the PC is on the phone's hotspot). See [No Tailscale](#no-tailscale-same-wi-fi-only).

You also need an **iPhone** with the free **Shortcuts** app, which is already installed on most iPhones. For Android, see [Android and other phones](#android-and-other-phones).

---

## Step 1: Download Phone2Clip

1. At the top of this page, click the green **Code** button, then **Download ZIP**.

   <img src="docs/01-download-zip.png" width="640" alt="GitHub Code button, Download ZIP">

2. Open your **Downloads** folder. Right-click **phone2clip-main.zip** → **Extract All…** → **Extract**.
3. Move the extracted **phone2clip-main** folder somewhere it can stay for good, e.g. your user folder (`C:\Users\<you>\`). Phone2Clip runs from this folder in the background, so **don't delete or move it later**.

## Step 2: Install it on the PC

1. Open the **phone2clip-main** folder. **Right-click an empty spot** inside it and choose **Open in Terminal**.

   <img src="docs/02-open-terminal.png" width="640" alt="Right-click in the folder, Open in Terminal">

   *On Windows 10:* hold **Shift**, right-click an empty spot, and choose **Open PowerShell window here**.

2. Copy this line, paste it into the window (right-click pastes), and press **Enter**:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

3. Wait about a minute. When it finishes, you'll see a green **Done**:

   <img src="docs/03-install.png" width="640" alt="Installer output ending with Done">

   **First time using Tailscale Funnel?** The window may show a link and ask you to enable Funnel. Open the link, click **Enable**, then run the same command again.

4. A **setup page with two QR codes** opens in your browser. Leave it open for the next step. Keep this page private, because it contains your secret key.

That's it for the PC. Phone2Clip now runs quietly in the background and starts by itself whenever you log in.

## Step 3: Copy your personal link to the iPhone

1. Point the **iPhone Camera** at **QR code 1** on the setup page and tap the link that appears. Safari opens.

   <img src="docs/04-setup-page.png" width="640" alt="Setup page with two QR codes; scan code 1">

2. In Safari, **tap the address bar**, then **Select All** → **Copy**.

   <img src="docs/05-copy-url.png" width="320" alt="Safari address bar selected, Copy">

> These images use example values. Your address and key will be different, and that's expected.

## Step 4: Make the "To Laptop" Shortcut

Open the **Shortcuts** app → tap **+** (top right) → tap the name at the top and call it **To Laptop**.

**4a. What it receives.**

1. Tap the **ⓘ** button at the bottom of the screen and turn on **Show in Share Sheet** (C). Tap **Done**. A **Receive … from Share Sheet** block now appears at the top of your shortcut.
2. In that block, tap the blue input types and choose **Any** (A).
3. Under *If there's no input*, tap **Continue** and change it to **Get Clipboard** (B). That's what lets Back Tap send whatever you've copied.

<img src="docs/06-shortcut-input.png" width="320" alt="Receive Any from Share Sheet, If there's no input: Get Clipboard, Show in Share Sheet on">

**4b. The actions.** Use the search bar at the bottom to add these, in order:

1. **Repeat with Each**: tap its input and choose **Shortcut Input**.
2. **Get Contents of URL**: drag it *inside* the Repeat.
   - Tap the URL field and **paste** your link (D). It ends with `name=`.
   - With the cursor at the very end, tap **Repeat Item** above the keyboard, tap it again, and choose **Name**.
   - Tap the **⌄ / Show More** arrow: set **Method** to **POST**, **Request Body** to **File**, and **File** to **Repeat Item** (E).
3. **Show Notification**: inside the Repeat, under Get Contents of URL. Tap its text and choose **Contents of URL** (G). It tells you what arrived.

<img src="docs/07-shortcut-actions.png" width="480" alt="Repeat, Get Contents of URL with POST/File/Repeat Item, Show notification">

Tap **Done**.

> Don't add a "Convert to PNG" step. It makes photos several times bigger and breaks text and video. The PC handles every format by itself.

## Step 5: Turn on Back Tap (one-gesture sending)

On the iPhone: **Settings → Accessibility → Touch → Back Tap → Double Tap** → scroll down to *Shortcuts* and pick **To Laptop** (F).

<img src="docs/08-back-tap.png" width="320" alt="Back Tap, Double Tap, To Laptop selected">

## Step 6: Test it

1. On the iPhone, copy some text, for example from Notes.
2. **Double-tap the back of the iPhone.** A notification says **Text copied (… chars)**.
3. On the PC, click into any text box and press **Ctrl+V**.

If the notification says something else, see [What the notification means](#what-the-notification-means).

---

## Everyday use

| To send… | On the iPhone | Then on the PC |
|---|---|---|
| Something you **copied** (image or text) | **Double-tap the back** of the phone | Ctrl+V |
| **Photos or videos** | Photos → select → **Share → To Laptop** | Ctrl+V |
| A **file** (PDF, document, …) | Files app → **Share → To Laptop** | Ctrl+V in File Explorer or a chat |

What Ctrl+V pastes on the PC:

| You sent | Ctrl+V pastes |
|---|---|
| Text | the text |
| One image or screenshot (PNG, JPEG, HEIC…) | the image |
| A video, PDF or any other file | the file. Paste it into File Explorer, Telegram, WhatsApp, Slack, email… |
| Several items in a row | all of them together, as files |

- **Saved copies:** everything except text is also saved in **Pictures → FromPhone**.
- **Clipboard history:** press **Win+V** on the PC to see your recent text and images. If Win+V shows nothing, turn it on in *Settings → System → Clipboard → Clipboard history*.

### What the notification means

| Notification | Meaning |
|---|---|
| `Text copied (42 chars)` / `Image on clipboard (512 KB)` | It worked. Press Ctrl+V. |
| `3 items ready to paste together` | Several items: paste them in File Explorer or a chat app. |
| `Wrong key` | The link in the Shortcut is wrong or cut off. Redo [Step 3](#step-3-copy-your-personal-link-to-the-iphone) and paste it again. |
| `Phone sent an empty item` | iOS sent nothing for that item. Share it again. |
| An error page or `Bad Gateway` | The PC is off or asleep, or the link is missing `/p2c`. |
| **No notification at all** | The Shortcut got no input. Check step 4a: **Get Clipboard** under *If there's no input*. |

---

## PC → phone ("From Laptop")

Copy anything on the PC (text, an image or screenshot, or files in File Explorer), then **triple-tap the back of your iPhone**. It's now on the phone's clipboard, ready to paste.

**Make a second Shortcut** (Shortcuts → **+** → name it **From Laptop**) with these actions:

```
Get Contents of URL   https://<your address>/p2c/clip?k=<your key>     (Method: GET)
If  Contents of URL  has any value
    Copy to Clipboard   Contents of URL
    Show Notification   "Copied from laptop"
Otherwise
    Show Notification   "Laptop clipboard is empty or private"
End If
```

For the URL, take your link from Step 3 and change the end: `/p2c/up?k=…&name=` becomes **`/p2c/clip?k=…`** (keep your key, and delete `&name=`).

Then: **Settings → Accessibility → Touch → Back Tap → Triple Tap → From Laptop**.

| Copied on the PC | Arrives on the phone as |
|---|---|
| Text | text |
| An image or screenshot | an image |
| One file in File Explorer | that file. Paste it into Files, Mail, chats… |
| Several files or a folder | one `From laptop.zip` |

- **Passwords stay private.** Anything a password manager copies (1Password, Bitwarden, KeePass, …) is marked as private, and Phone2Clip refuses to hand it out.
- **Size limit:** 300 MB per send.
- **Other phones:** the web page from QR code 2 has a **Get the laptop's clipboard** button.

> ⚠️ With this feature, your secret key also **reads** your PC clipboard. Keep it private, and rotate it (`install.ps1 -NewKey`) if it was ever shown in a screenshot or shared.

---

## Optional: faster photo uploads

When iOS shares a photo, it sends a full-quality JPEG of 7–8 MB, which can take 30 seconds on mobile data. To send a ~2 MB version with no visible quality loss, add these inside the Repeat, **above** Get Contents of URL:

```
Get Type of  Repeat Item
If  Type  contains  Image
    Convert Image  Repeat Item  to HEIF   (Quality 90%)
    Set Variable  Item  to  Converted Image
Otherwise
    Set Variable  Item  to  Repeat Item
End If
```

Then change **Get Contents of URL → File** to **Item**. Videos, files and text are untouched.

## Is it safe?

- **Private by default.** Tailscale Funnel gives your PC a public HTTPS address such as `https://my-pc.tail1234.ts.net`. Phone2Clip only uses the path `/p2c`, and anything else you serve is left alone.
- **Every request needs your secret key.** Without it, the PC just answers "not found". The key is 22 random characters, far too many to guess.
- **What the key unlocks:** sending items to your PC clipboard, and reading what's currently on it (the [PC → phone](#pc--phone-from-laptop) feature). Nothing else on your PC can be reached: no files, folders or screen. Password-manager copies are never handed out.
- **If your key leaks,** for example in a screenshot of your Shortcut, run `install.ps1 -NewKey` in the folder, then redo Step 3 and paste the new link into your Shortcuts.

## Battery

- **PC:** idle at **0% CPU** and about 30–45 MB of RAM. It only does work in the moment something arrives. It doesn't keep the PC awake, so if the PC is asleep, sending fails until it wakes.
- **Phone:** nothing runs in the background. The Shortcut only runs when you trigger it.

## No Tailscale (same Wi-Fi only)

Run the installer like this instead:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -LanOnly
```

If Windows asks whether to allow Python on the network, click **Allow**. Everything else is the same, but sending only works while the phone and PC are on the same network.

## Android and other phones

Scan **QR code 2** on the setup page. It opens a simple upload page in any phone browser: pick photos, videos or files, or paste text and images into the box. Add it to your Home Screen for one-tap access. Android users can also make a one-tap shortcut with an app like *HTTP Shortcuts*. Set it to POST the shared file to the same link as in Step 3.

## Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognized | Reinstall Python and **tick "Add python.exe to PATH"**, then close and reopen the terminal. |
| "running scripts is disabled" | Use the exact command from Step 2. It includes `-ExecutionPolicy Bypass`. |
| Nothing arrives | Open `log.txt` in the phone2clip folder: it records every request, with the key hidden. Check that the task exists by running `Get-ScheduledTask Phone2Clip` in a terminal. |
| The PC was asleep | Phone2Clip restarts when you unlock the PC. Just send again. |
| HEIC photos arrive as files, not images | In the folder, run `python -m pip install pillow-heif`, then log out and back in. |
| Can't open `.heic` files in Windows Photos | Install **HEIF Image Extensions** from the Microsoft Store. Pasting works without it. |
| Lost the setup page | Run the installer again. It keeps your key and reopens the page. |

## Uninstall

In the phone2clip folder, open the terminal (Step 2) and run:

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
```

This removes the background task and the public address. Your files in Pictures → FromPhone are kept. Then delete the folder and the Shortcut.

## What's in this folder

| File | What it is |
|---|---|
| `phone2clip.py` | The receiver: a small background server that puts items on the Windows clipboard |
| `install.ps1` | Installs everything and opens the QR setup page |
| `uninstall.ps1` | Removes the background task and the public address |
| `docs/` | Images used in this guide |
| `token.txt`, `setup.html`, `log.txt` | Created on your PC by the installer. Private and never uploaded |

## License

MIT
