# LEYA MOULD admin module map

The admin page is a shared shell. Domain behavior is loaded as separate
deferred scripts from `admin/index.html`; a module owns its form state and
calls only its matching `/api/admin/*` boundary.

| Domain | Browser module | Responsibility |
| --- | --- | --- |
| Shell bridge | `assets/xuyi-admin-bridge.js` | Authenticated session/bootstrap compatibility only |
| Inquiries/forms | `assets/admin-forms.js` | Lead list, inquiry detail and form configuration |
| Blog/news | `assets/admin-blog.js` | Blog editing and D1 article workflow |
| Media | `assets/admin-media.js`, `admin-media-replace.js` | R2 upload, replacement and media metadata |
| YouTube videos | `assets/admin-youtube-videos.js` | YouTube URL/title/date records |
| Security | `assets/admin-security.js` | Admin path, password and session controls |
| Site settings | `assets/admin-site-settings.js` | Brand, languages, contacts and shared settings |
| Structured content | `assets/admin-structured-content.js` | Page copy, banners, product-family structured fields and page bodies |
| Product SEO | `assets/admin-product-seo.js` | Product SEO metadata only |
| Reviews | `assets/admin-reviews.js` | Verified review records only |
| Model references | `assets/admin-model-references.js` | Source-linked model evidence and R2 references |
| Manual publish queue | `assets/admin-scheduler.js` | Explicit queue actions; no timer/automatic publication |
| Publish handoff | `assets/admin-publish.js` | Release status and manual handoff controls |

`admin-structured-content.js` is a content-domain coordinator, not a second
renderer and not a substitute for the API modules. The old `admin-content.js`
filename is only a loader for bookmarked shells and is not loaded by the
canonical admin page. New features must be added to the smallest matching
domain script and documented here. Do not create a new global state object or
a second API client in a domain script.

