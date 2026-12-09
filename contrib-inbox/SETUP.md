# Set up the Jhorle suggestion inbox (Google Sheet + Drive, free)

This takes about 5 minutes. You need a Google account. Suggestions will go into a Google Sheet you own, and voice recordings will go into a Drive folder you own.

## 1. Make the Sheet
1. Open https://sheets.new and sign in with the Google account that should own the suggestions.
2. Name the sheet **Jhorle suggestions**. Click the title "Untitled spreadsheet" in the top left to rename it.

## 2. Add the script
1. In the sheet's menu, click **Extensions → Apps Script**.
2. Delete everything in the editor. Paste in the whole contents of **Code.gs** (it's in this folder).
3. Click the **Save** icon (the floppy disk).

## 3. Publish it as a web app
1. Click the blue **Deploy** button, then **New deployment**.
2. Click the gear next to "Select type" and choose **Web app**.
3. Fill in the form:
   - Description: `Jhorle inbox`
   - Execute as: **Me**
   - Who has access: **Anyone**
4. Click **Deploy**, then **Authorize access**, and choose your account.
5. Google will warn "Google hasn't verified this app". It's your own script, so click **Advanced**, then **Go to … (unsafe)**, then **Allow**.
6. Copy the **Web app URL**. It ends in `/exec`.

## 4. Send the URL to Claude
Paste the `/exec` URL into the thread. Claude adds it to the website and app. Suggestions people have already saved on their phones will then be sent automatically.

## Reviewing suggestions
- A **Suggestions** tab appears in the sheet after the first suggestion arrives. Each row is one suggestion: a new word, a fix, or a voice recording.
- Read the row, and listen to the voice file if there is one (the link is in the **Voice file** column). Then set **Status** to **approved** or **rejected**.
- Approved words, fixes and voices show up for everyone the next time they open Jhorle.
- Voice files are stored in the Drive folder **Jhorle voices**. Approved voices are played from there, so don't delete them.

## If you change the script later
1. Paste the new **Code.gs** over the old one and click **Save**.
2. In the toolbar's function menu pick **authorize** and click **Run**. If Google asks for permissions, allow them (this is what lets voice recordings be saved to Drive).
3. Go to **Deploy → Manage deployments**, click the pencil icon, choose **Version: New version**, then click **Deploy**. This keeps the same URL.
