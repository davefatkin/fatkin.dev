# fatkin.dev

Source for [fatkin.dev](https://fatkin.dev), Dave Fatkin's site: projects, writing and resume. It is a static site built with [Hugo](https://gohugo.io) and hand-written templates. There is no theme, no JavaScript framework and no build step besides Hugo.

## Public mirror

The public copy of this repo is a filtered, code-only mirror of a private repo. It is synced automatically. Posts, photos and the resume are not included and are not covered by the MIT license.

Changes go through issues, not pull requests. `tests/test_ghost_urls.py` and the checks that read real content only run in the private repo. In the public copy they are absent or skipped.

## Requirements

Docker. The scripts run the official Hugo image, pinned by digest, so nothing else needs installing. Python 3 runs the tests.

## Everyday commands

| Command | What it does |
|---|---|
| `scripts/serve` | Live preview at http://localhost:1313/, drafts included |
| `scripts/hugo` | Run Hugo with any arguments, the same way production does (no network) |
| `python3 -m unittest discover -s tests` | Build test sites and check the output |
| `scripts/admin-stage` | Assemble the admin into `tmp/admin` (see [Admin](#admin)) |
| `scripts/admin-deploy <ssh-host>` | Stage the admin and copy it to the server that hosts it |

## Layout

| Path | What lives there |
|---|---|
| `content/` | Pages as Markdown. Posts and projects are page bundles: a folder with `index.md` and its images |
| `layouts/` | Templates. `_partials/` holds shared pieces, `_markup/` the render hooks for images, links, code blocks and tables, `_shortcodes/` the shortcodes |
| `assets/css/`, `assets/js/` | Stylesheets and the one small script, bundled and fingerprinted by Hugo |
| `static/` | Copied as is: fonts, favicon, the default share image |
| `archetypes/` | Front matter templates for `hugo new` |
| `admin/` | The Sveltia CMS admin: its page, config and pinned version |
| `tests/` | Python tests and the fixture sites they build |

## Writing

New post: `scripts/hugo new content posts/my-post/index.md`, or use the admin. Posts live at `/writing/<folder>/` and start as drafts. External links open in a new tab automatically.

Post front matter:

| Field | Notes |
|---|---|
| `title` | Sentence case |
| `date` | With a time zone offset, e.g. `2026-11-20T09:00:00-05:00`. A future date keeps the post out of the build until then |
| `tags` | Optional list, e.g. `["Projects", "Self-hosted"]` |
| `summary` | Optional; used in lists and link previews. Defaults to the opening words |
| `image`, `image_alt` | Cover image (a file in the post's folder) and its alt text |
| `image_anchor` | Optional crop focus for the 3:2 cover: `smart` (default), `center`, `top`, `bottom`, `left`, `right` or a corner like `top left` |
| `draft` | `true` keeps it unpublished. Published posts say `draft: false` explicitly, because the admin fills a missing field with its default |

Projects (`content/projects/<name>/index.md`) add `role`, `when`, `stack`, `links` (label, url and `kind`: `github`, `demo` or `link`), `weight` (order) and `featured` (shown on the home page). See `archetypes/` for both.

### Images

- Put images in the page's own folder and reference them by file name: `![Ein asleep on the couch](ein.jpg)`.
- Every image needs real alt text. The build fails on missing or blank alt text, and on images hosted on other sites.
- Images are resized to WebP at several widths when the site builds. The originals are never published, so their metadata never leaves the repo, but strip location data from phone photos before committing anyway.
- Check photos for anything private before committing: collar tags, mail, screens, other people.
- A round photo beside a paragraph: `{{< portrait src="ein.jpg" alt="Ein (dog)" side="right" >}}` on the line before the paragraph's text. About's own portrait comes from its `portrait` and `portrait_alt` fields.

### Code blocks

Fenced code gets a header with its language and a copy button. Add a file name or a custom label:

````markdown
```yaml {title="compose.yml"}
```sh {label="Before"}
````

Inline code that would wrap moves to the next line whole.

## Resume

`content/resume/` holds the resume (`resume.json` plus `dave-fatkin-resume.pdf`). The `/resume/` page and its Markdown and text downloads are generated from the JSON. The public copy never includes a phone number or street address; no template reads those fields.

## Admin

[Sveltia CMS](https://github.com/sveltia/sveltia-cms) at `blog-admin.example.com`. It signs in with Forgejo and commits straight to `main`, so publishing from it works like any other push.

- `admin/config.json` defines the collections and fields. A test checks it against the archetypes, the real content and the templates, so a new front matter field needs adding in both places.
- `admin/sveltia.json` pins the Sveltia version and its npm checksum. To upgrade, change the version and `integrity` (from `https://registry.npmjs.org/@sveltia/cms/<version>`, field `dist.integrity`), run the tests, then `scripts/admin-deploy <ssh-host>`.
- `admin/cover-crop.js` replaces the cover crop select on posts with a picker that shows the cover cut to 3:2 at each anchor, the way Hugo crops it. Smart shows the whole image, since Hugo picks that crop when the site builds. The anchor names still come from `config.json`.
- Uploads are converted to WebP in the browser, capped at 2400 px, with metadata removed. Only uploads are allowed, not image URLs.

## Publishing

Pushes to `main` are built with the same pinned Hugo image and deployed automatically. A failed build leaves the live site as it was.

## Tests

`tests/` builds small fixture sites under `tests/fixtures/` (plus the real content) with the pinned Hugo image and checks the HTML: URLs, head tags, images, accessibility details, the admin config and more. Run them before pushing:

```sh
python3 -m unittest discover -s tests
```
