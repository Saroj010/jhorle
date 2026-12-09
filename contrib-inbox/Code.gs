/**
 * Jhorle suggestion inbox (Google Apps Script, free).
 * Receives word suggestions, corrections and voice recordings from the Jhorle website/app,
 * writes them to the "Suggestions" sheet and saves voice files in a Drive folder.
 * Review: change the Status cell to "approved" (or "rejected"). Approved rows are published
 * back to the app automatically (doGet) and appear for everyone on the next app load.
 */
const SHEET = 'Suggestions';
const FOLDER = 'Jhorle voices';
const HEAD = ['Time','ID','Kind','Status','Magar (Roman)','Magar (Devanagari)','English','Nepali','Variety','Word being fixed','Was','Note','App language','Voice file','Voice file ID'];
const MAX_AUDIO_B64 = 1400000; // about 1 MB of audio (a few seconds is ~50 KB)

function sheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(SHEET);
  if (!sh) {
    sh = ss.insertSheet(SHEET);
    sh.appendRow(HEAD);
    sh.setFrozenRows(1);
    sh.getRange(1, 1, 1, HEAD.length).setFontWeight('bold');
    const rule = SpreadsheetApp.newDataValidation().requireValueInList(['pending', 'approved', 'rejected'], true).build();
    sh.getRange('D2:D').setDataValidation(rule);
  }
  return sh;
}
function folder_() {
  const it = DriveApp.getFoldersByName(FOLDER);
  return it.hasNext() ? it.next() : DriveApp.createFolder(FOLDER);
}
const clip_ = (v, n) => String(v == null ? '' : v).slice(0, n || 300);
/** Run this once from the editor (select "authorize" and press Run) to grant Sheet + Drive access. */
function authorize() { sheet_(); folder_(); }
const out_ = o => ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const d = JSON.parse(e.postData.contents);
    if (d.app !== 'jhorle-web' || ['new', 'fix', 'audio'].indexOf(d.kind) < 0) return out_({ ok: false, error: 'bad request' });
    const sh = sheet_();
    const id = clip_(d.id, 40);
    if (id && sh.getRange('B:B').createTextFinder(id).matchEntireCell(true).findNext()) return out_({ ok: true, dup: true });
    let link = '', fileId = '';
    if (d.kind === 'audio') {
      if (!d.audio || d.audio.length > MAX_AUDIO_B64) return out_({ ok: false, error: 'audio too large' });
      const type = /^(audio|video)\/[a-z0-9.+-]+$/.test(d.audioType || '') ? d.audioType : 'audio/webm';
      const name = (clip_(d.roman, 40) || 'word') + '-' + id + (/mp4|m4a|aac/.test(type) ? '.m4a' : /ogg/.test(type) ? '.ogg' : '.webm');
      try {
        const blob = Utilities.newBlob(Utilities.base64Decode(d.audio), type, name);
        const f = folder_().createFile(blob);
        fileId = f.getId();
        link = f.getUrl();
        try { f.setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW); } catch (shareErr) { link += ' (not shared: ' + shareErr + ')'; }
      } catch (driveErr) {
        // Keep the suggestion even if Drive fails, and show why in the Voice file column.
        link = 'Drive error: ' + clip_(driveErr, 200);
      }
    }
    sh.appendRow([new Date(), id, d.kind, 'pending', clip_(d.roman, 80), clip_(d.dev, 80), clip_(d.en, 200), clip_(d.ne, 200),
      clip_(d.variety, 20), clip_(d.target, 80), d.was ? clip_(JSON.stringify(d.was), 300) : '', clip_(d.note, 500), clip_(d.ui, 5), link, fileId]);
    return out_({ ok: true });
  } catch (err) {
    return out_({ ok: false, error: String(err) });
  } finally {
    lock.releaseLock();
  }
}

/** Approved suggestions, read by the app (no personal data is published).
 *  With ?a=<file id> it returns that approved voice file as base64, so the app can play it. */
function doGet(e) {
  const rows = sheet_().getDataRange().getValues().slice(1);
  const want = e && e.parameter && e.parameter.a;
  if (want) {
    const ok = rows.some(r => String(r[3]).toLowerCase() === 'approved' && String(r[14]) === want);
    if (!ok) return out_({ ok: false, error: 'not approved' });
    try {
      const blob = DriveApp.getFileById(want).getBlob();
      return out_({ ok: true, type: blob.getContentType() || 'audio/webm', data: Utilities.base64Encode(blob.getBytes()) });
    } catch (err) {
      return out_({ ok: false, error: String(err) });
    }
  }
  const list = rows.filter(r => String(r[3]).toLowerCase() === 'approved').map(r => ({
    id: String(r[1]), kind: String(r[2]), roman: String(r[4]), dev: String(r[5]), en: String(r[6]), ne: String(r[7]),
    variety: String(r[8]), target: String(r[9]),
    audio: r[14] ? 'https://drive.google.com/uc?export=download&id=' + r[14] : '', file: String(r[14] || '')
  }));
  return out_({ ok: true, words: list });
}
