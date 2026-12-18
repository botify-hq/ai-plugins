---
name: botify-pageworkers
description: >
  Use when the user asks to change what their site's pages contain with Botify
  PageWorkers: titles, meta descriptions, H1, canonicals, blocks of HTML
  inserted in the page, FAQ, structured data (JSON-LD), on a
  list of URLs, on the pages whose URL matches a pattern (path, host, query
  string, regex), or on the whole site. Also use it before calling
  pageworkers_get_or_create_optimization, pageworkers_push_items_to_optimization
  or html_pageworkers_preview; when writing a PageWorkers template, extract or
  URL scope; when a template renders empty, escaped HTML or broken JSON-LD;
  when a push to an optimization fails or replaced other items; or when the
  user asks what PageWorkers can change and how.
---

# PageWorkers

PageWorkers rewrites a site's pages as they are delivered: it changes the
title, the meta description, the H1, the canonical, inserts HTML in the page or
adds a JSON-LD block. The site's HTML at the origin does not change.

An **optimization** (a PageWorkers module of type PAGE_EDITOR) is three things:

1. **Its scope**: which pages it changes.
2. **Its variables**: the values its templates use.
3. **Its actions**: what it changes on the page, each with a template.

An optimization the tools create is a **draft**. Nothing changes on the site
until the user reviews it and publishes it in Botify. Create one only when the
user asked for a change to their pages.

| Need | Read |
|---|---|
| Every field of `pageworkers_get_or_create_optimization`, actions, scope rules, extracts, complete examples | `references/optimization-config.md` |
| Where variables come from, Nunjucks and Liquid, escaping, loops, JSON-LD templates, previewing | `references/templates-and-variables.md` |
| Filling a URL-list optimization from a SQL query, and what a push replaces | `references/push.md` |

## Choose the scope first

The scope decides where the values can come from. Pick it from the source of
the values, not from the number of pages.

| Scope | `scope` argument | Pages it changes | Values from | Items and push |
|---|---|---|---|---|
| URL list (`mapping`) | omitted or `null` | the URLs of its items | its items, extracts, default variables | yes |
| URL pattern (`pattern`) | a rule group | every page whose URL matches the rules | extracts, default variables | no |
| Whole site (`all`) | `"all"` | every page of the site | extracts, default variables | no |

- **URL list** when the new value is different on each page and does not come
  from the page itself: text written by an LLM, rows of a table, a CSV. Each
  item is a URL with its values. Example: a meta description written for each
  of 2,000 products.
- **URL pattern** when the change is the same on every matching page, or is
  built from what the page already shows. Example: add "Brand: X" under the H1
  of every page under `/p/`, X read from `.product-brand`.
- **Whole site** only when every page of the site must change, for example a
  JSON-LD `Organization` block. Prefer a pattern when the change concerns one
  page type.

An optimization with a pattern or the whole site **has no items**: it takes no
`data_schema`, no `entries`, and `pageworkers_push_items_to_optimization`
refuses it.

## Variables

A template reads three kinds of variables, under `{{ name }}`:

- **Default variables**, on every page, with no setup: `_currentUrl`,
  `_currentHost`, `_currentPath`, `_currentQueryString`, `_currentTitle`,
  `_currentDescription`, `_currentCanonical`, `_currentH1`. Prefer them to an
  extract that reads the same thing.
- **Extracts**: values the optimization reads from the page with a CSS
  selector or from a JSON-LD block. Four kinds: one value, every value, a
  list of objects, a JSON-LD block. With `requiredCondition`, a page where the
  value is missing is left unchanged.
- **Item fields** (URL list only): the fields of `data_schema`, one value per
  URL, given in `entries` or pushed from a SQL query.

Templates are rendered with Nunjucks unless the site is set to Liquid. Nunjucks
escapes HTML: write `{{ intro_html | safe }}` to insert HTML held in a
variable, and `| safe` on the variables of `description` and `canonical`. In a
JSON-LD template, write each value with `{{ name | dump }}` with Nunjucks or
`{{ name | json }}` with Liquid, never inside quotes. See
`references/templates-and-variables.md`.

## Steps

1. **Read a real page of the scope** with `html_pageworkers_preview`: set
   `include_default_variables` to see the default variables,
   `detect_json_ld_types` to list its JSON-LD blocks, and `selectors` to test
   CSS selectors (one per element the actions target or the extracts read).
2. **Test the extracts** with `html_pageworkers_preview` `extracts`, on two or
   three pages of the scope, including one where the value is missing.
3. **Preview the templates** with `html_pageworkers_preview` `templates`. Set
   `options.use_liquid_engine` only if the site uses Liquid.
4. **Create the optimization** with `pageworkers_get_or_create_optimization`.
   Give the user the `url` of the result.
5. **URL list only: fill the items**, either with `entries` at creation (a few
   URLs) or with `pageworkers_push_items_to_optimization` (a SQL query).
6. **Tell the user it is a draft**: they review it and publish it in Botify.

When `html_pageworkers_preview` is not available, tell the user that the
selectors and templates were not tested on a page, and ask them to check the
draft in Botify before they publish it.

## Things that go wrong

- **An optimization is found by its name.** If one with the same name exists on
  the project, the tool returns it as it is (`created: false`) and ignores the
  configuration you sent. To change an existing optimization, the user edits it
  in Botify; to create another one, use another name. Give each optimization a
  name of its own, from the job and the scope: `Brand under H1 - product
  pages`, not `Brand`. A name has at most 60 characters, a description 255.
- **A push replaces every item of the draft**, those of earlier pushes included.
- **HTML from a variable shows as text**, or the meta description shows
  `&#39;`: Nunjucks escaped it. Add `| safe`.
- **The JSON-LD block is missing**: a value holding `"` broke the JSON. Write
  `{{ name | dump }}` (Liquid: `{{ name | json }}`), not `"{{ name }}"`.
- **The title or the H1 is built with `elementInnerHtml`**: use the `title` and
  `h1` actions, whose template is the new text alone, without tags.
- **The template outputs nothing on some pages**: an extract found nothing.
  Add a `requiredCondition` (`exists`) so these pages are left unchanged, or a
  default with `{% if %}` (Liquid: `{% if name != blank %}`, since an empty
  string counts as a value there).
- **A regex rule matches too much**: a regex matches anywhere in the field.
  Anchor it: `^/p/[0-9]+$`.
- **An empty rule group is refused.** PageWorkers runs it on every page with
  the JavaScript tag and on no page through the delivery API. For every page,
  use scope `"all"`.
- **Key names differ between tools.** The creation tool writes extracts in
  camelCase (`cssSelector`), like PageWorkers. `html_pageworkers_preview`
  takes its `extracts` argument in snake_case (`css_selector`), but the
  extracts inside a `templates` entry in camelCase.
- **Bots only or mobile only.** The tool creates optimizations for bots and
  users, on every device. The user changes that in Botify after creation.
