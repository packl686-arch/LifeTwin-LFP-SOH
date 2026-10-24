// 鱼小豆留言墙 API：GET /api/wall 拉取最新留言，POST /api/wall 盖章
// 其余路径交还静态资源（assets-first 模式下通常到不了这里）

const BAD_WORDS = ['赌博', '博彩', '裸聊', '枪支', '毒品', '代孕', '刷单', '加微信', '加v', '+v', '转账', '办证'];

// 同一 IP（哈希）8 秒内只允许发一条，以数据库为准
const RATE_MS = 8000;
// isolate 内快速通道，省一次查询
const lastPost = new Map();

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' },
  });
}

function clean(s, max) {
  return String(s == null ? '' : s).replace(/\s+/g, ' ').trim().slice(0, max);
}

async function ipHash(ip) {
  const data = new TextEncoder().encode('lele:' + ip);
  const buf = await crypto.subtle.digest('SHA-256', data);
  return [...new Uint8Array(buf)].slice(0, 8).map((b) => b.toString(16).padStart(2, '0')).join('');
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname === '/api/wall') {
      if (request.method === 'GET') {
        const { results } = await env.DB
          .prepare('SELECT nick, text, ts FROM messages ORDER BY id DESC LIMIT 50')
          .all();
        return json({ ok: true, messages: results || [] });
      }

      if (request.method === 'POST') {
        let body;
        try { body = await request.json(); } catch (e) { return json({ ok: false, error: 'bad' }, 400); }

        const nick = clean(body.nick, 20);
        const text = clean(body.text, 60);
        if (!nick || !text) return json({ ok: false, error: 'empty' }, 400);

        const bad = BAD_WORDS.find((w) => text.includes(w) || nick.includes(w));
        if (bad) return json({ ok: false, error: 'banned' }, 400);

        const ip = request.headers.get('CF-Connecting-IP') || 'unknown';
        const ih = await ipHash(ip);
        const now = Date.now();

        const last = lastPost.get(ih) || 0;
        if (now - last < RATE_MS) return json({ ok: false, error: 'too fast' }, 429);
        const recent = await env.DB
          .prepare('SELECT ts FROM messages WHERE ip_hash = ? ORDER BY id DESC LIMIT 1')
          .bind(ih)
          .first();
        if (recent && now - recent.ts < RATE_MS) {
          lastPost.set(ih, now);
          return json({ ok: false, error: 'too fast' }, 429);
        }

        await env.DB
          .prepare('INSERT INTO messages (nick, text, ts, ip_hash) VALUES (?, ?, ?, ?)')
          .bind(nick, text, now, ih)
          .run();
        lastPost.set(ih, now);
        if (lastPost.size > 5000) lastPost.clear();
        return json({ ok: true });
      }

      return json({ ok: false, error: 'method' }, 405);
    }

    return env.ASSETS.fetch(request);
  },
};
