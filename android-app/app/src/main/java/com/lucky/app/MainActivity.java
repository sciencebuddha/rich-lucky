package com.lucky.app;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Looper;
import android.webkit.GeolocationPermissions;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

public class MainActivity extends Activity {

    private static final java.util.concurrent.ExecutorService PROXY_POOL =
            java.util.concurrent.Executors.newFixedThreadPool(4);

    private WebView webView;
    private ValueCallback<Uri[]> filePathCallback;
    private static final int FILE_CHOOSER_REQUEST = 1001;
    private static final int PERMISSION_REQUEST = 1002;
    private GeolocationPermissions.Callback geoCallback;
    private String geoOrigin;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        webView = new WebView(this);
        setContentView(webView);

        WebSettings s = webView.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        s.setAllowContentAccess(true);
        // file:// 页面跨域调 https API（福彩官方接口无 CORS 头）
        s.setAllowUniversalAccessFromFileURLs(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setJavaScriptCanOpenWindowsAutomatically(true);

        // 缩放支持
        s.setSupportZoom(true);
        s.setBuiltInZoomControls(true);
        s.setDisplayZoomControls(false);
        // 允许 file:// 页面加载 https 接口数据
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);

        webView.setWebViewClient(new WebViewClient() {
            // 拦截福彩/体彩 API 请求：后台线程发请求（绕过 CORS），
            // 再包装成带 Access-Control-Allow-Origin 的响应返回给 JS
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                final String url = request.getUrl().toString();
                if (!url.startsWith("https://www.cwl.gov.cn/") &&
                    !url.startsWith("https://webapi.sporttery.cn/")) return null;

                final java.util.concurrent.atomic.AtomicReference<WebResourceResponse> ref =
                        new java.util.concurrent.atomic.AtomicReference<>();
                final CountDownLatch latch = new CountDownLatch(1);
                PROXY_POOL.execute(new Runnable() {
                    @Override
                    public void run() {
                        HttpURLConnection conn = null;
                        try {
                            conn = (HttpURLConnection) new URL(url).openConnection();
                            conn.setConnectTimeout(12000);
                            conn.setReadTimeout(12000);
                            conn.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36");
                            conn.setRequestProperty("Accept", "application/json, text/plain, */*");
                            // 官方接口有反爬校验，按域名补充来源头
                            if (url.startsWith("https://www.cwl.gov.cn/")) {
                                conn.setRequestProperty("Referer", "https://www.cwl.gov.cn/ygkj/wqkjgg/ssq/");
                            } else {
                                conn.setRequestProperty("Referer", "https://static.sporttery.cn/");
                                conn.setRequestProperty("Origin", "https://static.sporttery.cn");
                            }
                            String method = request.getMethod();
                            if (method != null && !method.equals("GET")) conn.setRequestMethod(method);
                            conn.connect();
                            int code = conn.getResponseCode();
                            InputStream is = (code >= 200 && code < 400) ? conn.getInputStream() : conn.getErrorStream();
                            if (is != null) {
                                byte[] body = MainActivity.this.readBytes(is);
                                is.close();
                                Map<String, String> headers = new HashMap<>();
                                String ct = conn.getContentType();
                                if (ct == null || ct.isEmpty()) ct = "application/json; charset=utf-8";
                                headers.put("Content-Type", ct);
                                headers.put("Access-Control-Allow-Origin", "*");
                                headers.put("Cache-Control", "no-store");
                                ref.set(new WebResourceResponse(ct, "UTF-8", code,
                                        code >= 200 && code < 400 ? "OK" : "Error",
                                        headers, new ByteArrayInputStream(body)));
                            }
                        } catch (Exception e) {
                            // 失败返回 null，让 WebView 回退到默认 fetch（页面显示"接口不可用"）
                        } finally {
                            if (conn != null) conn.disconnect();
                            latch.countDown();
                        }
                    }
                });
                try {
                    latch.await(14, TimeUnit.SECONDS);
                } catch (InterruptedException ignored) {}
                return ref.get();
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            // 文件选择（拍照/扫码的 input type=file）
            @Override
            public boolean onShowFileChooser(WebView webView, ValueCallback<Uri[]> callback,
                                             FileChooserParams fileChooserParams) {
                if (filePathCallback != null) filePathCallback.onReceiveValue(null);
                filePathCallback = callback;
                Intent i = fileChooserParams.createIntent();
                startActivityForResult(i, FILE_CHOOSER_REQUEST);
                return true;
            }

            // 定位权限
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) {
                geoOrigin = origin;
                geoCallback = callback;
                if (MainActivity.this.checkSelfPermission(
                        Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
                    MainActivity.this.requestPermissions(
                            new String[]{Manifest.permission.ACCESS_FINE_LOCATION}, PERMISSION_REQUEST);
                } else {
                    callback.invoke(origin, true, false);
                }
            }

            // 摄像头权限（BarcodeDetector 等）
            @Override
            public void onPermissionRequest(PermissionRequest request) {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
                    request.grant(request.getResources());
                }
            }
        });

        // 申请摄像头权限
        if (this.checkSelfPermission(Manifest.permission.CAMERA)
                != PackageManager.PERMISSION_GRANTED) {
            this.requestPermissions(
                    new String[]{Manifest.permission.CAMERA}, PERMISSION_REQUEST);
        }

        webView.loadUrl("file:///android_asset/lucky-numbers.html");
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == FILE_CHOOSER_REQUEST) {
            if (filePathCallback != null) {
                Uri[] results = null;
                if (resultCode == RESULT_OK && data != null) {
                    String dataString = data.getDataString();
                    if (dataString != null) results = new Uri[]{Uri.parse(dataString)};
                }
                filePathCallback.onReceiveValue(results);
                filePathCallback = null;
            }
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == PERMISSION_REQUEST) {
            if (geoCallback != null) {
                boolean granted = grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED;
                geoCallback.invoke(geoOrigin, granted, false);
                geoCallback = null;
            }
        }
    }

    private byte[] readBytes(InputStream is) throws java.io.IOException {
        ByteArrayOutputStream buf = new ByteArrayOutputStream();
        byte[] tmp = new byte[8192];
        int n;
        while ((n = is.read(tmp)) != -1) buf.write(tmp, 0, n);
        return buf.toByteArray();
    }

    @Override
    public void onBackPressed() {
        if (webView.canGoBack()) webView.goBack();
        else super.onBackPressed();
    }
}
