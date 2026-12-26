/* 왕글씨 전기기능사 퀴즈 — 오프라인 캐시용 서비스 워커 (PWA/PWABuilder 포장용)
   index.html + manifest.json + 아이콘을 기기에 캐시해 인터넷 없이도 앱이 열리게 합니다.
   앱 내용을 고친 뒤에는 CACHE_NAME의 v1을 v2로 올려 주세요. */
const CACHE_NAME = "wanggeulssi-electric-quiz-v4";
const ASSETS = [
  "./",
  "./index.html",
  "./manifest.json",
  "./icon-192.png",
  "./icon-512.png",
  "./icon-maskable-512.png"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    const oldCaches = keys.filter((k) => k !== CACHE_NAME);
    await Promise.all(oldCaches.map((k) => caches.delete(k)));
    await self.clients.claim();
    // 예전 캐시가 있던 기기(업데이트)면, 활성화가 끝난 뒤에 열려 있는 화면을 새 페이지로 한 번 새로 고칩니다.
    // (활성화 도중 navigate를 기다리면 새 요청이 막혀 멈추므로 waitUntil 밖에서 실행합니다.)
    if (oldCaches.length) {
      setTimeout(() => {
        self.clients.matchAll({ type: "window" }).then((clients) => {
          clients.forEach((c) => { if (c.navigate) c.navigate(c.url).catch(() => null); });
        });
      }, 300);
    }
  })());
});

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  const req = event.request;
  // 화면(HTML) 열기는 네트워크를 먼저 확인해 새 버전을 바로 받고, 오프라인이면 캐시로 엽니다.
  if (req.mode === "navigate") {
    event.respondWith(
      fetch(req)
        .then((response) => {
          if (response && response.status === 200 && response.type === "basic") {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return response;
        })
        .catch(() => caches.match(req).then((cached) => cached || caches.match("./index.html")))
    );
    return;
  }
  event.respondWith(
    caches.match(req).then((cached) => {
      const network = fetch(req)
        .then((response) => {
          if (response && response.status === 200 && response.type === "basic") {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return response;
        })
        .catch(() => cached);
      return cached || network;
    })
  );
});
