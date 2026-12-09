package app.jhorle.magar;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.speech.tts.TextToSpeech;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;
import android.content.SharedPreferences;

import java.util.Locale;

/** Jhorle: the Magar course in a full-screen WebView. It opens the live site (so the app updates itself
 *  whenever the website is updated); the site's service worker keeps an offline copy, and if the site can't
 *  be reached on a first launch without internet, the copy built into the app (assets/index.html) is used.
 *  Adds what a plain WebView lacks: text-to-speech (Nepali voice, else Hindi), microphone access
 *  for speaking practice, external links in the browser, and the back button. */
public class MainActivity extends Activity {
    private WebView web;
    private TextToSpeech tts;
    private boolean ttsReady = false;
    private Locale magarLocale = null;
    private boolean warned = false;
    private PermissionRequest pendingMic = null;
    private static final int MIC = 7;
    private static final int PICK = 8;
    private ValueCallback<Uri[]> pendingFile = null;
    static final String LIVE = "https://saroj010.github.io/jhorle/";
    static final String LOCAL = "file:///android_asset/index.html";
    private boolean fellBack = false;
    private boolean skipResume = false; // returning from the file picker or mic prompt: don't reload

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(Color.parseColor("#0b6e4f"));
        web = new WebView(this);
        setContentView(web);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        web.addJavascriptInterface(new Bridge(), "JhorleNative");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if ("file".equals(u.getScheme()) || u.toString().startsWith(LIVE)) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception e) { }
                return true;
            }
            @Override
            public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError err) {
                if (r.isForMainFrame() && !fellBack) { fellBack = true; v.loadUrl(LOCAL); }
            }
            @Override
            public void onReceivedSslError(WebView v, android.webkit.SslErrorHandler h, android.net.http.SslError e) {
                h.cancel();
                if (!fellBack && e.getUrl() != null && e.getUrl().startsWith(LIVE)) { fellBack = true; v.loadUrl(LOCAL); }
            }
            @Override
            public void onReceivedHttpError(WebView v, WebResourceRequest r, android.webkit.WebResourceResponse res) {
                if (r.isForMainFrame() && res.getStatusCode() >= 400 && !fellBack) { fellBack = true; v.loadUrl(LOCAL); }
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            /** Lets "Choose a file" open the phone's file picker (a plain WebView ignores file inputs). */
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (pendingFile != null) pendingFile.onReceiveValue(null);
                pendingFile = cb;
                Intent i = new Intent(Intent.ACTION_GET_CONTENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("audio/*");
                skipResume = true;
                try { startActivityForResult(Intent.createChooser(i, "Choose a recording"), PICK); }
                catch (Exception e) { pendingFile = null; cb.onReceiveValue(null); return false; }
                return true;
            }
            @Override
            public void onPermissionRequest(PermissionRequest req) {
                runOnUiThread(() -> {
                    boolean audio = false;
                    for (String r : req.getResources()) if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(r)) audio = true;
                    if (!audio) { req.deny(); return; }
                    if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                        req.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
                    } else {
                        pendingMic = req;
                        skipResume = true;
                        requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, MIC);
                    }
                });
            }
        });
        tts = new TextToSpeech(this, status -> {
            if (status != TextToSpeech.SUCCESS) return;
            for (Locale l : new Locale[]{new Locale("ne", "NP"), new Locale("ne"), new Locale("hi", "IN")}) {
                int a = tts.isLanguageAvailable(l);
                if (a >= TextToSpeech.LANG_AVAILABLE) { magarLocale = l; break; }
            }
            ttsReady = true;
        });
        if (state != null) web.restoreState(state);
        else web.loadUrl(LIVE);
    }

    @Override
    protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        if (code == PICK && pendingFile != null) {
            Uri u = (result == RESULT_OK && data != null) ? data.getData() : null;
            pendingFile.onReceiveValue(u != null ? new Uri[]{u} : null);
            pendingFile = null;
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        if (code == MIC && pendingMic != null) {
            if (res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED)
                pendingMic.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
            else pendingMic.deny();
            pendingMic = null;
        }
    }

    /** If the app fell back to its built-in copy (no internet at launch), try the live site again when it is reopened. */
    @Override
    protected void onResume() {
        super.onResume();
        if (skipResume) { skipResume = false; return; }
        if (fellBack && web != null) { fellBack = false; web.loadUrl(LIVE); }
    }

    @Override
    protected void onSaveInstanceState(Bundle out) { super.onSaveInstanceState(out); web.saveState(out); }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("(function(){var s=document.getElementById('sheet');if(s){s.remove();return 1}var b=document.getElementById('back')||document.getElementById('quit');if(b){b.click();return 1}return 0})()",
            v -> { if (!"1".equals(v)) finish(); });
    }

    @Override
    protected void onDestroy() {
        if (tts != null) tts.shutdown();
        web.destroy();
        super.onDestroy();
    }

    private class Bridge {
        private void say(String text, String lang, int mode) {
            if (!ttsReady || text == null) return;
            Locale want = "en".equals(lang) ? Locale.US : magarLocale;
            if (want == null) {
                want = Locale.getDefault();
                if (!warned) {
                    warned = true;
                    runOnUiThread(() -> Toast.makeText(MainActivity.this,
                        "No Nepali voice on this phone. Add one in Settings > Text-to-speech for better sound.", Toast.LENGTH_LONG).show());
                }
            }
            tts.setLanguage(want);
            tts.setSpeechRate("en".equals(lang) ? 0.95f : 0.8f);
            tts.speak(text, mode, null, "j" + System.nanoTime());
        }
        @JavascriptInterface public void speak(String text, String lang) { say(text, lang, TextToSpeech.QUEUE_FLUSH); }
        @JavascriptInterface public void speakAdd(String text, String lang) { say(text, lang, TextToSpeech.QUEUE_ADD); }
        @JavascriptInterface public void stop() { if (tts != null) tts.stop(); }
        @JavascriptInterface public void save(String json) {
            getSharedPreferences("jhorle", MODE_PRIVATE).edit().putString("state", json).apply();
        }
        @JavascriptInterface public String load() {
            return getSharedPreferences("jhorle", MODE_PRIVATE).getString("state", "");
        }
        @JavascriptInterface public String version() { return Build.VERSION.RELEASE; }
    }
}
