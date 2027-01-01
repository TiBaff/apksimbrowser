# apksimbrowser

Запуск Android-APK прямо в браузере: статическая страница на Vercel, образ Android и
снапшоты берутся из релиза [wasmdroid](https://github.com/Aditya1404Sal/wasmdroid)
(MIT) на GitHub Releases. Своего хранилища и серверов не требуется.

## Как устроено

- `public/` — страница wasmdroid (`wasmdroid-page.zip` из релиза v0.0.1), работает
  целиком на клиенте: Linux-ядро в WebAssembly, arm64-эмулятор с JIT, LineageOS 24
  (Android 17) в WebGL2. Скачанное хранится в OPFS браузера, APK перетаскивается на
  страницу или ставится через «Install APK».
- `vercel.json`:
  - заголовки `COOP: same-origin`, `COEP: require-corp`, `CORP: same-origin`
    (нужны для SharedArrayBuffer/cross-origin isolation);
  - rewrites `/files/distros/android-25b3694716302df8.erofs` и
    `/lineage/v6/**/{home.kwsnap.gz,data.kwsparse.gz}` → ассеты релиза wasmdroid
    (`set-1080-4cpus-home.kwsnap.gz` и т.п.). Список соответствий — из
    `local/release.json` в репозитории wasmdroid.
  - `lineage/v6/**/*.json` (манифесты) лежат в `public/` статикой.
- `api/session.js` — заглушка `/session`: страница делает handshake с Turnstile и
  получает cookie `wd`; у нас проверять нечего, отвечаем `{ ok: true }` + cookie.
- `scripts/serve.py` — локальный предпросмотр, повторяющий `vercel.json`
  (заголовки, `/session`, проксирование с поддержкой `Range`): `python scripts/serve.py`,
  затем http://127.0.0.1:3000.

## Ограничения

- Сеть внутри Android: `/wisp/` (WebSocket-релей) на Vercel не работает —
  serverless не держит WebSocket. Приложения, которым нужен интернет
  (Play/microG, загрузки), работать не будут; офлайн-приложения запускаются.
- Внешние rewrites Vercel → GitHub Releases: GitHub отвечает 302 на
  `objects.githubusercontent.com`. Локальный предпросмотр редирект повторяет;
  поведение прокси Vercel нужно проверить на деплое. Если редирект не
  последуется — заменить rewrites на свой бакет (Cloudflare R2) или другой
  статический хостинг файлов.
- Страница поддерживает только arm64-приложения; нужен браузер с JSPI и WebGL2
  (Chrome/Edge/Firefox на компьютере), ~2.5 ГБ памяти вкладке.

## Планы

- Формат `.apksim`: экспорт/импорт отдельного приложения вместе с его данными
  (через tty/adb API страницы wasmdroid).
