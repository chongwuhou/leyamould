import { publicVideoTitleSelection, spanishSeedTitle } from "../_shared/youtube-videos.js";

const json = (body, status = 200) => Response.json(body, {
  status,
  headers: { "cache-control": "no-store", "x-robots-tag": "noindex,nofollow,noarchive" }
});

export async function onRequestGet(context) {
  const db = context.env.LEYA_DB;
  if (!db) return json({ error: "LEYA_DB unavailable" }, 503);
  try {
    const locale = new URL(context.request.url).searchParams.get("locale") === "es" ? "es" : "en";
    // A video is public only when the requested language has its own reviewed
    // title. Never substitute English text into the Spanish response.
    const selection = publicVideoTitleSelection(locale);
    const query = db.prepare(`SELECT id,video_id,youtube_url,title,title_en,title_es,description,category,thumbnail_url,source,status,published_at,sort_order,created_at,updated_at
      FROM leya_youtube_videos
      WHERE status='published' AND ${selection.predicate}
      ORDER BY sort_order ASC, created_at DESC, id ASC LIMIT 500`);
    const rows = (await (selection.values.length ? query.bind(...selection.values) : query).all()).results || [];
    return json({ items: rows.map(row => {
      const titleEn = String(row.title_en || "").trim() || String(row.title || "").trim();
      const titleEs = spanishSeedTitle(row.video_id, row.title_es, { includeMissing: true });
      return {
        id: row.id,
        videoId: row.video_id,
        youtubeUrl: row.youtube_url,
        title: locale === "es" ? titleEs : titleEn,
        titleEn,
        titleEs,
        description: row.description || "",
        category: row.category || "mould-trial",
        thumbnailUrl: row.thumbnail_url || ("https://i.ytimg.com/vi/" + row.video_id + "/mqdefault.jpg"),
        source: row.source || "youtube",
        status: row.status || "published",
        publishedAt: row.published_at,
        sortOrder: row.sort_order,
        createdAt: row.created_at,
        updatedAt: row.updated_at
      };
    }) });
  } catch (error) {
    return json({ error: "Unable to read YouTube videos" }, 503);
  }
}
