package org.nuxel.penguru;

import android.app.Activity;
import android.app.ActivityManager;
import android.content.Intent;
import android.net.Uri;
import android.webkit.JavascriptInterface;
import org.json.JSONObject;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Single-flight, app-private GGUF import and inference for the bundled ARM64 worker. */
public final class LocalGguf {
    static final int PICK = 5614;
    private static final String[] HASH = {
        "2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d",
        "8827d0e2850e47cb78fe13bdb583618be9c07dab1f20149c0918e5c399a3733c",
        "dec96e8cf2e11b613bb46513dec485377f9ca5a351e71712ee0e244f287c6790"
    };
    private static final long[] SIZE = {105454432L, 2778282752L, 2783446304L};
    private static final String[] NAME = {"SmolLM2", "ChatBird", "CodeBird"};
    private static final AtomicBoolean busy = new AtomicBoolean();
    private final Activity owner;
    private final File worker, root;
    private final ScheduledExecutorService timer = Executors.newSingleThreadScheduledExecutor();
    private volatile Process process;
    private volatile boolean cancelled, closed;
    private volatile String info = "Select a verified model to import.";
    private volatile String current = "", status = "idle", error = "";
    private final StringBuffer output = new StringBuffer();

    LocalGguf(Activity activity) {
        owner = activity;
        root = new File(activity.getNoBackupFilesDir(), "gguf");
        worker = new File(activity.getApplicationInfo().nativeLibraryDir, "libpenguru-local.so");
    }
    private File model(int slot) { return new File(new File(root, HASH[slot]), "model.gguf"); }

    @JavascriptInterface public boolean available() { return worker.canExecute(); }
    @JavascriptInterface public String details() {
        StringBuilder text = new StringBuilder(info);
        for (int i=0; i<SIZE.length; i++) if (model(i).length()==SIZE[i]) text.append(" · ").append(NAME[i]);
        return text.toString();
    }
    @JavascriptInterface public void pick() {
        if (!available() || closed || busy.get()) return;
        owner.runOnUiThread(() -> {
            Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE);
            try { owner.startActivityForResult(intent, PICK); }
            catch (RuntimeException e) { info = "No document picker available."; }
        });
    }
    void install(Uri uri) {
        if (closed || uri == null || !"content".equals(uri.getScheme()) || !busy.compareAndSet(false,true)) return;
        info = "Verifying GGUF…";
        new Thread(() -> {
            File tmp = null;
            try {
                if (!root.isDirectory() && !root.mkdirs()) throw new IOException();
                tmp = File.createTempFile("import-", ".part", root);
                MessageDigest digest = MessageDigest.getInstance("SHA-256");
                long bytes = 0;
                try (InputStream in = owner.getContentResolver().openInputStream(uri);
                     FileOutputStream out = new FileOutputStream(tmp)) {
                    byte[] buf = new byte[262144];
                    int n;
                    while ((n = in.read(buf)) != -1) {
                        bytes += n;
                        if (closed || bytes > SIZE[2] || root.getUsableSpace() < 134217728L) throw new IOException();
                        digest.update(buf,0,n);
                        out.write(buf,0,n);
                    }
                    out.getFD().sync();
                }
                StringBuilder hash = new StringBuilder();
                for (byte b : digest.digest()) hash.append(String.format(java.util.Locale.ROOT,"%02x",b & 255));
                for (int i=0; i<SIZE.length; i++) {
                    if (bytes != SIZE[i] || !HASH[i].equals(hash.toString())) continue;
                    File target = model(i);
                    if (!target.getParentFile().isDirectory() && !target.getParentFile().mkdirs()) throw new IOException();
                    Files.move(tmp.toPath(),target.toPath(),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
                    info = "Verified " + NAME[i];
                    return;
                }
                info = "Unrecognized GGUF. Check the release notes for exact hashes.";
            } catch (Exception e) { info = "Import failed. Check permission and free space."; }
            finally { if (tmp != null) tmp.delete(); busy.set(false); }
        }, "gguf-import").start();
    }

    @JavascriptInterface public synchronized String start(String id, String route, String prompt, boolean small) {
        if (closed || !available()) return "ARM64 worker unavailable";
        if (busy.get() && current.isEmpty()) return "Worker or import busy";
        if (!("CHAT".equals(route) || "CODE".equals(route)) || prompt == null || prompt.trim().isEmpty()
            || prompt.length()>8000 || id == null || id.length()>100) return "Invalid request";
        int slot = small ? 0 : ("CHAT".equals(route) ? 1 : 2);
        File file = model(slot);
        if (file.length()!=SIZE[slot]) return "Import " + NAME[slot] + " in Connection first";
        ActivityManager.MemoryInfo mem = new ActivityManager.MemoryInfo();
        owner.getSystemService(ActivityManager.class).getMemoryInfo(mem);
        if (mem.lowMemory || mem.availMem < SIZE[slot] + 536870912L) return "Not enough available RAM";
        if (!busy.compareAndSet(false,true)) return "Worker or import busy";
        current = id;
        cancelled = false;
        output.setLength(0);
        status = "generating";
        error = "";
        new Thread(() -> generate(file, slot, prompt, mem.availMem), "gguf-generate").start();
        return "";
    }

    private void generate(File file, int slot, String prompt, long ram) {
        ScheduledFuture<?> timeout = null;
        Process child = null;
        String outcome = "error";
        try {
            JSONObject options = new JSONObject().put("context",ram > SIZE[slot]+1073741824L ? 2048 : 1024)
                    .put("threads",Math.min(4,Runtime.getRuntime().availableProcessors())).put("max_tokens",256);
            JSONObject job = new JSONObject().put("op","generate").put("model",NAME[slot].toLowerCase(java.util.Locale.ROOT))
                    .put("package_dir",file.getParent()).put("options",options).put("prompt",prompt);
            if (slot==1) job.put("chat_template","chatml");
            if (closed || cancelled) return;
            final Process running = new ProcessBuilder(worker.getAbsolutePath()).directory(root)
                    .redirectError(new File("/dev/null")).start();
            child = running;
            process = running;
            timeout = timer.schedule(() -> running.destroyForcibly(),180,TimeUnit.SECONDS);
            if (closed || cancelled) return;
            try (OutputStream stdin = running.getOutputStream()) {
                stdin.write(job.toString().getBytes(StandardCharsets.UTF_8));
            }
            boolean loaded = false, done = false, unloaded = false;
            int tokens = 0;
            try (BufferedReader reader = new BufferedReader(new InputStreamReader(running.getInputStream(),StandardCharsets.UTF_8))) {
                String line;
                while ((line=reader.readLine())!=null) {
                    if (cancelled || closed) return;
                    JSONObject event = new JSONObject(line);
                    String type = event.getString("event");
                    if (done && !unloaded && type.equals("unloaded")) { unloaded=true; continue; }
                    if (done || line.length()>65536) throw new IOException();
                    if (type.equals("loading") && !loaded) continue;
                    if (type.equals("loaded") && !loaded) {
                        if (!(slot==2 ? "qwen35" : "llama").equals(event.getString("architecture"))) throw new IOException();
                        loaded=true;
                    } else if (type.equals("token") && loaded && ++tokens<=256) {
                        output.append(event.getString("text"));
                        if (output.length()>65536) throw new IOException();
                    } else if (type.equals("done") && loaded && event.getInt("generated_tokens")==tokens
                            && !output.toString().trim().isEmpty()) done=true;
                    else throw new IOException();
                }
            }
            if (running.waitFor()==0 && done) outcome="done";
        } catch (Exception e) { error="Local inference failed. Check memory, model and prompt length."; }
        finally {
            if (timeout!=null) timeout.cancel(false);
            if (child!=null) {
                child.destroyForcibly();
                try { child.waitFor(5,TimeUnit.SECONDS); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
            }
            process=null;
            if (outcome.equals("error") && error.isEmpty()) error="Worker exited before completing the response.";
            status=cancelled ? "cancelled" : outcome;
            busy.set(false);
        }
    }

    @JavascriptInterface public synchronized String poll(String id) {
        try {
            if (current.equals(id)) return new JSONObject().put("status",status).put("output",status.equals("error") ? "" : output.toString())
                    .put("error",error).toString();
        } catch (Exception ignored) {}
        return "{\"status\":\"error\",\"error\":\"Session ended\"}";
    }
    @JavascriptInterface public synchronized void cancel(String id) {
        if (!current.equals(id) || !"generating".equals(status)) return;
        cancelled=true;
        Process running=process;
        if (running!=null) running.destroyForcibly();
    }
    void close() { closed=true; cancel(current); timer.shutdownNow(); }
}
