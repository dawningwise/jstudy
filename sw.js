// 오프라인용 서비스 워커. 네트워크 우선: 인터넷이 되면 항상 최신 내용, 안 되면 마지막으로 본 내용을 보여 준다.
// 화면 파일 목록을 바꾸면 CACHE 이름의 숫자를 올린다(예전 캐시는 activate에서 지움).
// 같은 주소(dawningwise.github.io)의 다른 앱(jcert 등)과 캐시 저장소를 함께 쓰므로 'jstudy-' 캐시만 건드린다.
const CACHE = 'jstudy-v1';
const SHELL = ['./', 'index.html', 'app.js', 'style.css', 'manifest.json', 'data/catalog.json', 'icons/icon-192.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith('jstudy-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET' || new URL(r.url).origin !== location.origin) return; // 글꼴 등 외부는 브라우저에 맡김
  e.respondWith(
    fetch(r, { cache: 'no-cache' })
      .then(res => {
        if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(r, copy)); }
        return res;
      })
      .catch(() => caches.open(CACHE).then(c => c.match(r, { ignoreSearch: true })
        .then(m => m || (r.mode === 'navigate' ? c.match('index.html') : Response.error()))))
  );
});
