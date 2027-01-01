// /session: in upstream wasmdroid the Worker checks a Turnstile token and hands out a
// signed `wd` cookie, which then gates /files/* and /wisp/. On our own deployment there
// is nothing to protect (the files are public GitHub release assets), but the page
// still performs the handshake, so we answer it with a same-shaped response.
export function POST() {
	return new Response(JSON.stringify({ ok: true }), {
		status: 200,
		headers: {
			"content-type": "application/json",
			"cache-control": "no-store",
			"x-wasmdroid": "1",
			"set-cookie": "wd=local; Path=/; Max-Age=43200; HttpOnly; Secure; SameSite=Strict",
		},
	});
}
