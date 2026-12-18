# Templates and variables

Each action renders its template on each page of the scope. The result is the
new title, the new meta description, the HTML to insert, or the JSON-LD block.
**An empty result changes nothing on the page.**

## Variables

| Source | Names | Available in |
|---|---|---|
| Default variables | `_currentUrl`, `_currentHost`, `_currentPath`, `_currentQueryString`, `_currentTitle` (text of the title), `_currentDescription` (content of the meta description), `_currentCanonical` (href of the canonical), `_currentH1` (text of the first H1), `_currentDevice`, `_currentBotId`, `_currentEnvironment` | every optimization |
| Extracts | the `identifier` of each extract | every optimization |
| Item fields | the `identifier` of each `data_schema` field | URL list only |

- The default variables also exist with a `$` prefix (`$currentH1`); write
  the `_` form, which both engines read.
- `_currentPath` has no query string.
- Give extracts and item fields different names.

## The template engine

PageWorkers renders templates with **Nunjucks**, unless the site is set to
**Liquid** in Botify. Both read:

- `{{ name }}` for a value, `{{ product.offers.price }}` for a key of an object;
- `{% if name %}...{% endif %}` and `{% if name %}...{% else %}...{% endif %}`;
- `{% for tag in tags %}...{% endfor %}` over a list.

They differ on escaping and on filters.

**Nunjucks (the default)** escapes HTML in every action but JSON-LD: `&`
becomes `&amp;`, `'` becomes `&#39;`, and `<b>` shows as text.

- `title`, `h1`, `elementInnerHtml`: the result is written as HTML, so the
  escaping is right for text: `{{ _currentH1 }} | Shop`. To insert HTML held
  in a variable, write `{{ intro_html | safe }}`.
- `description`, `canonical`: the result is written into an attribute, which
  the page escapes itself. Write every variable with `| safe`, or `L'été`
  becomes `L&#39;été` in the meta description: `{{ meta_description | safe }}`.
- `addStructuredData` (JSON-LD): values are not escaped. Write a value as JSON,
  quotes included, with `{{ name | dump }}`.

**Liquid** escapes nothing.

- `title`, `h1`, `elementInnerHtml`: escape a text value with
  `{{ brand | escape }}`; write HTML as it is: `{{ intro_html }}`.
- `description`, `canonical`: write values as they are.
- JSON-LD: write a value as JSON with `{{ name | json }}`.

When you do not know the engine, ask the user, or write templates for Nunjucks,
the default.

## JSON-LD templates

A JSON-LD template is a JSON document with placeholders. Never put a
placeholder inside quotes: a value holding `"` breaks the JSON, and the block
is lost. The examples below are written for Nunjucks; with Liquid, write
`| json` where they write `| dump`.

```text
Wrong:  {"@type": "Product", "name": "{{ _currentH1 }}"}
Right:  {"@type": "Product", "name": {{ _currentH1 | dump }}}
```

`dump` writes strings with their quotes, lists and objects as JSON:
`"keywords": {{ tags | dump }}` gives `"keywords": ["a","b"]`. A missing value
gives `null`. Tags are allowed in a JSON-LD template, as long as the result is
JSON; leave out a key whose value is missing:

```text
{"@context": "https://schema.org", "@type": "Product", "name": {{ _currentH1 | dump }}{% if price %}, "offers": {"@type": "Offer", "price": {{ price | dump }}}{% endif %}}
```

For a URL-list optimization, you can also build the whole document in the push
query (`TO_JSON_STRING` in BigQuery), and make the template that one
placeholder: `{{ faq_jsonld }}`.

After rendering, PageWorkers escapes every `<` of the block, so a value cannot
close the `<script>` element.

## Lists and objects

`multiValue` gives a list of strings, `arrayOfObjects` a list of objects,
`jsonLd` an object:

```text
<ul class="pw-tags">{% for tag in tags %}<li>{{ tag }}</li>{% endfor %}</ul>

<table class="pw-specs">{% for row in specs %}<tr><th>{{ row.label }}</th><td>{{ row.value }}</td></tr>{% endfor %}</table>

Price: {{ product.offers.price }}
```

On a page where the list is empty, the first line still writes an empty
`<ul>`. Wrap it as the next section shows: `{% if tags | length %}` with
Nunjucks, `{% if tags != blank %}` with Liquid.

## Pages where a value is missing

A `singleValue` extract that finds no element, or an item field with no value,
renders as an empty string. The rest of the template still renders:
`Brand: {{ brand }}` gives `Brand: ` on a page with no brand. Two ways to
leave these pages unchanged:

- **One action:** wrap the template in a condition, so that it renders empty.
  - Nunjucks: `{% if brand %}<p>Brand: {{ brand }}</p>{% endif %}`. An empty
    list counts as a value there: test a list with `{% if tags | length %}`.
  - Liquid counts an empty string and an empty list as values, so
    `{% if brand %}` is not enough. Write
    `{% if brand != blank %}<p>Brand: {{ brand | escape }}</p>{% endif %}`,
    which also leaves out a null value and blank text.
- **The whole optimization:** give the extract a `requiredCondition`
  (`{"operator": "exists"}`). No action of the optimization runs on a page that
  fails it. An empty string or an empty list fails `exists`.

An `elementInnerHtml` action whose `cssSelector` matches nothing fails on that
page, and **the actions after it in the list do not run there**; the ones
before it are applied. Put an action whose target may be missing last, or in an
optimization of its own. Only the first element the selector matches is
changed.

## Previewing

`html_pageworkers_preview` fetches one URL and runs PageWorkers' code on it:

| Argument | Returns |
|---|---|
| `include_default_variables: true` | the default variables of the page |
| `detect_json_ld_types: true` | the `@type` of each JSON-LD block of the page |
| `selectors` | for each CSS selector (a string), the elements it matches |
| `extracts` | the value of each extract: a map from a name to an extract, keys in snake_case |
| `templates` | the rendered result of each template |
| `options.use_liquid_engine` | renders `templates` with Liquid instead of Nunjucks |

`extracts` takes the keys in snake_case (`css_selector`, `extract_type`,
`container_selector`):

```json
{"brand": {"kind": "singleValue", "css_selector": ".product-brand", "extract_type": "getElementInnerText"}}
```

Each entry of `templates` is a JSON **string** holding `template`, `extracts`
(the same map, keys in camelCase this time) and `data` (values for the item
fields, to preview a URL-list optimization):

```json
"{\"template\": \"{% if brand %}<p>Brand: {{ brand }}</p>{% endif %}\", \"extracts\": {\"brand\": {\"kind\": \"singleValue\", \"cssSelector\": \".product-brand\", \"extractType\": \"getElementInnerText\"}}, \"data\": {}}"
```

The preview renders a template on the URL you give it. It checks neither the
scope nor the `requiredCondition` of the extracts: a rendered result does not
mean the optimization runs on that page. Check that the URL matches the scope,
and compare the values that `extracts` returns with the conditions.

It also differs from the site in three ways:

- **An extract finds nothing.** A single-value extract whose selector matches
  no element gets an empty string, and the preview returns the result with a
  warning: "Extract {{ brand }} does not exist in the preview URL." On the
  site, its value is null. The other kinds give what the site gives: an empty
  list, or null for a JSON-LD extract.
- **A variable has no value.** The preview fails where the site renders
  nothing: on a variable that is not defined (an item field missing from
  `data`, a misspelled name) and, with Nunjucks, on a template that outputs a
  null value, such as a JSON-LD extract that found no block. Nunjucks answers
  "One or more variables present in the template are not defined."; Liquid
  names the variable. Put such a value inside `{% if name %}`, and give the
  item fields a value in `data` when you preview a URL-list optimization.
- **Escaping.** With Nunjucks, the preview escapes HTML in every template,
  JSON-LD included: it shows `&quot;` where the site writes `"`. The Liquid
  preview escapes nothing, like the site.
