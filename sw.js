// Video Archive - Same-origin Service Worker streaming proxy
// Allows Android Chrome, Firefox, and non-showSaveFilePicker browsers to stream
// multi-GB chunked files straight into the browser download manager without RAM bloat.

const streams = new Map();

self.addEventListener("install", () => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("message", (event) => {
  const data = event.data;
  if (!data || !data.type) return;

  if (data.type === "KEEPALIVE") {
    return;
  }

  if (data.type === "REGISTER_STREAM") {
    const { id, filename, totalSize } = data;
    const port = event.ports && event.ports[0];
    if (!id || !port) return;

    streams.set(id, {
      filename: filename || "download.bin",
      totalSize: Number(totalSize) || 0,
      port,
    });

    port.postMessage({ type: "REGISTERED" });
  }
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  const marker = "/__va_dl/";
  const idx = url.pathname.indexOf(marker);
  if (idx === -1) return;

  const id = decodeURIComponent(url.pathname.slice(idx + marker.length));
  const entry = streams.get(id);
  if (!entry) {
    event.respondWith(
      new Response("다운로드 세션을 찾을 수 없습니다.", { status: 404 })
    );
    return;
  }

  streams.delete(id);
  const { filename, totalSize, port } = entry;

  const stream = new ReadableStream({
    start(controller) {
      port.onmessage = (e) => {
        const msg = e.data;
        if (!msg || !msg.type) return;

        if (msg.type === "CHUNK") {
          try {
            controller.enqueue(new Uint8Array(msg.buffer));
            port.postMessage({ type: "ACK" });
          } catch (err) {
            port.postMessage({ type: "CANCEL" });
          }
        } else if (msg.type === "END") {
          try {
            controller.close();
          } catch (_) {}
          port.close();
        } else if (msg.type === "ERROR") {
          try {
            controller.error(new Error(msg.message || "전송 오류"));
          } catch (_) {}
          port.close();
        }
      };

      port.postMessage({ type: "READY" });
    },
    cancel() {
      port.postMessage({ type: "CANCEL" });
      port.close();
    },
  });

  const encodedName = encodeURIComponent(filename).replace(/['()]/g, escape);
  const asciiFallback = filename.replace(/[^\x20-\x7E]/g, "_").replace(/"/g, "");

  const headers = new Headers({
    "Content-Type": "application/octet-stream",
    "Content-Disposition": `attachment; filename="${asciiFallback || "download.bin"}"; filename*=UTF-8''${encodedName}`,
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
  });

  if (totalSize > 0) {
    headers.set("Content-Length", String(totalSize));
  }

  event.respondWith(new Response(stream, { status: 200, headers }));
});
