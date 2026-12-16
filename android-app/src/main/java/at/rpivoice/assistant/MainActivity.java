package at.rpivoice.assistant;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.DialogInterface;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputType;
import android.view.KeyEvent;
import android.view.Menu;
import android.view.MenuItem;
import android.webkit.HttpAuthHandler;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.Toast;

/**
 * WebView-Wrapper für die Web-UI des Pi Sprachassistenten.
 * Beim ersten Start nach der Pi-Adresse fragen (Menü: „Server ändern").
 */
public class MainActivity extends Activity {

    private static final String PREFS = "settings";
    private static final String KEY_URL = "server_url";
    private static final String DEFAULT_URL = "http://192.168.1.100:8000";

    private static final int MENU_SERVER = 1;
    private static final int MENU_RELOAD = 2;

    private WebView web;
    private PermissionRequest pendingAudioRequest;
    private static final int REQUEST_RECORD_AUDIO = 410;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        web = new WebView(this);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public void onReceivedHttpAuthRequest(WebView view, HttpAuthHandler handler, String host, String realm) {
                EditText username = new EditText(MainActivity.this);
                username.setHint("Benutzername");
                username.setSingleLine(true);
                EditText password = new EditText(MainActivity.this);
                password.setHint("Passwort");
                password.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
                password.setSingleLine(true);
                LinearLayout fields = new LinearLayout(MainActivity.this);
                fields.setOrientation(LinearLayout.VERTICAL);
                int pad = (int) (20 * getResources().getDisplayMetrics().density);
                fields.setPadding(pad, 0, pad, 0);
                fields.addView(username);
                fields.addView(password);
                runOnUiThread(() -> new AlertDialog.Builder(MainActivity.this)
                    .setTitle("Bei „" + host + "“ anmelden")
                    .setView(fields)
                    .setPositiveButton("Anmelden", (dialog, which) -> handler.proceed(
                        username.getText().toString(), password.getText().toString()))
                    .setNegativeButton("Abbrechen", (dialog, which) -> handler.cancel())
                    .setOnCancelListener(dialog -> handler.cancel())
                    .show());
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(PermissionRequest request) {
                runOnUiThread(() -> {
                    boolean audioOnly = true;
                    for (String resource : request.getResources()) {
                        if (!PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(resource)) audioOnly = false;
                    }
                    Uri origin = request.getOrigin();
                    Uri current = Uri.parse(web.getUrl() == null ? "" : web.getUrl());
                    boolean sameOrigin = origin != null && origin.getHost() != null && origin.getScheme() != null
                        && origin.getScheme().equals(current.getScheme())
                        && origin.getHost().equals(current.getHost())
                        && origin.getPort() == current.getPort();
                    if (!audioOnly || !sameOrigin) {
                        request.deny();
                    } else if (checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)
                            == PackageManager.PERMISSION_GRANTED) {
                        request.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
                    } else {
                        pendingAudioRequest = request;
                        requestPermissions(new String[]{android.Manifest.permission.RECORD_AUDIO}, REQUEST_RECORD_AUDIO);
                    }
                });
            }
        });

        String url = prefs().getString(KEY_URL, "");
        if (url == null || url.isEmpty()) {
            askServer(DEFAULT_URL, true);
        } else {
            web.loadUrl(url);
        }
    }

    private SharedPreferences prefs() {
        return getSharedPreferences(PREFS, MODE_PRIVATE);
    }

    private void askServer(String current, final boolean firstLaunch) {
        final EditText input = new EditText(this);
        input.setHint("http://<pi-ip>:8000");
        input.setText(current);
        input.setSelectAllOnFocus(true);
        input.setSingleLine(true);

        AlertDialog.Builder b = new AlertDialog.Builder(this);
        b.setTitle(firstLaunch ? "Pi-Server einrichten" : "Server ändern");
        b.setMessage("Adresse des Sprachassistenten eingeben:");
        b.setView(input);
        if (!firstLaunch) {
            b.setNegativeButton("Abbrechen", null);
        }
        b.setCancelable(firstLaunch);
        b.setPositiveButton("Verbinden", new DialogInterface.OnClickListener() {
            @Override
            public void onClick(DialogInterface dialog, int which) {
                String url = input.getText().toString().trim();
                Uri parsed = Uri.parse(url);
                String scheme = parsed.getScheme();
                if (parsed.getHost() == null || scheme == null ||
                        !(scheme.equalsIgnoreCase("http") || scheme.equalsIgnoreCase("https"))) {
                    Toast.makeText(MainActivity.this, "Bitte eine gültige http(s)-Adresse eingeben.", Toast.LENGTH_LONG).show();
                    return;
                }
                prefs().edit().putString(KEY_URL, url).apply();
                web.loadUrl(url);
            }
        });
        b.show();
    }

    @Override
    public boolean onCreateOptionsMenu(Menu menu) {
        menu.add(0, MENU_SERVER, 0, "Server ändern");
        menu.add(0, MENU_RELOAD, 1, "Neu laden");
        return true;
    }

    @Override
    public boolean onOptionsItemSelected(MenuItem item) {
        int id = item.getItemId();
        if (id == MENU_SERVER) {
            askServer(prefs().getString(KEY_URL, DEFAULT_URL), false);
            return true;
        }
        if (id == MENU_RELOAD) {
            web.reload();
            return true;
        }
        return super.onOptionsItemSelected(item);
    }

    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if (keyCode == KeyEvent.KEYCODE_BACK && web.canGoBack()) {
            web.goBack();
            return true;
        }
        return super.onKeyDown(keyCode, event);
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQUEST_RECORD_AUDIO && pendingAudioRequest != null) {
            if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                pendingAudioRequest.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
            } else {
                pendingAudioRequest.deny();
            }
            pendingAudioRequest = null;
        }
    }

    @Override
    protected void onPause() {
        super.onPause();
        web.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }
}
