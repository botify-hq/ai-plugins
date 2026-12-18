# Optimization configuration

`pageworkers_get_or_create_optimization` creates a PAGE_EDITOR optimization on
the project's website, or returns the one that already has its name. The
arguments below go in the tool's `item`.

| Field | Type | Default | What it is |
|---|---|---|---|
| `name` | string, 60 characters at most | required | Name of the optimization, and the key it is found by |
| `description` | string, 255 characters at most | `""` | Shown in Botify |
| `actions` | list of actions | required | What it changes on each page |
| `scope` | rule group, `"all"` or `null` | `null` | Which pages it changes (see SKILL.md) |
| `extracts` | list of extracts | `[]` | Values read from each page |
| `data_schema` | list of fields | `[]` | The fields of each item (URL list only) |
| `entries` | list of items | `[]` | Items given at creation (URL list only) |
| `split_testing_variant_group_size_percentage` | integer or `null` | `null` | Percentage of pages in the variant group of a split test; `null` for no split test |

The result holds `url` (the optimization in Botify: give it to the user),
`created` (`false` when an optimization with this name already existed: the
configuration you sent was ignored) and `module.stableId` (the `module_id` the
push tool takes).

The tool creates the optimization for bots and users (`context: always`) on
every device. The user can restrict it in Botify.

## Actions

Each action has an `actionType`, a `transformationType`, an `actionConfig` and
a `transformationConfig.template`. The template is rendered on each page with
the variables (see `templates-and-variables.md`); an empty result changes
nothing.

| `actionType` | What it changes | `transformationType` | `actionConfig` |
|---|---|---|---|
| `title` | the `<title>` | `template` | see the note below |
| `description` | the meta description | `template` | see the note below |
| `canonical` | the `href` of the canonical link | `template` | see the note below |
| `h1` | the page's H1 | `template` | see the note below |
| `elementInnerHtml` | the element the selector finds | `template` | `cssSelector` and `cssStrategy` |
| `addStructuredData` | adds a `<script type="application/ld+json">` block | `jsonLd` | `{}` |

`cssStrategy` places the rendered HTML relative to the first element that
`cssSelector` matches: `insertBefore` or `insertAfter` (next to the element),
`prepend` or `append` (inside it, at the start or the end), `replace` (replaces
its content).

The order of `actions` matters: an `elementInnerHtml` action whose selector
matches nothing on a page stops the actions after it on that page.

**Note:** the tool asks for an `actionConfig` with `cssSelector` and
`cssStrategy` on `title`, `description`, `canonical` and `h1`, but PageWorkers
does not read it for these actions: send the element they change, for example
`{"cssSelector": "title", "cssStrategy": "replace"}`. Write the template as
`templates-and-variables.md` says for each action: `description` and
`canonical` need `| safe` on their variables with Nunjucks.

The tool cannot create the other PageWorkers actions (custom JavaScript,
editing an existing JSON-LD block). The user adds them in Botify.

## Scope rules

A rule group is `{"combinator": "and" | "or", "rules": [...]}`. Each entry of
`rules` is a rule or another group, and every group needs at least one entry.

A rule is `{"field": ..., "operator": ..., "value": ...}`:

| `field` | The part of the page URL it reads | For `https://shop.example.com/p/12?color=red` |
|---|---|---|
| `url` | the whole URL | `https://shop.example.com/p/12?color=red` |
| `host` | the host | `shop.example.com` |
| `path` | the path, without the query string | `/p/12` |
| `query_string` | the query string, without `?` | `color=red` |
| `protocol` | the protocol | prefer `url` with `startsWith` |

| `operator` | Matches when the field... |
|---|---|
| `equals` | is the value |
| `contains` | contains the value |
| `startsWith` | starts with the value |
| `endsWith` | ends with the value |
| `regex` | contains a match of the regular expression; anchor it with `^` and `$` to match the whole field |

Each operator has its negation with a leading `!`: `!equals`, `!contains`,
`!startsWith`, `!endsWith`, `!regex`.

`and` matches when every rule matches, `or` when one does.

**The tool refuses an empty group**: PageWorkers would run it on every page
with the JavaScript tag, and on no page through the delivery API. To change
every page, use scope `"all"`.

Product pages under `/p/`, except the print versions, on the main host:

```json
{
  "combinator": "and",
  "rules": [
    {"field": "host", "operator": "equals", "value": "shop.example.com"},
    {"field": "path", "operator": "regex", "value": "^/p/[0-9]+$"},
    {"field": "query_string", "operator": "!contains", "value": "print=1"}
  ]
}
```

## Extracts

An extract reads a value on each page. Its `identifier` is the variable name
in the templates; `name` is shown in Botify. Every extract has a `kind`:

| `kind` | Reads | Value in the templates |
|---|---|---|
| `singleValue` | the first element that `cssSelector` matches | a string, or nothing when no element matches |
| `multiValue` | every element that `cssSelector` matches | a list of strings |
| `arrayOfObjects` | every element that `containerSelector` matches, and inside each one, one value per field | a list of objects |
| `jsonLd` | the first JSON-LD block of the page whose `@type` is `type` | an object |

`extractType` says what to read from an element: `getElementInnerText` (its
text), `getElementInnerHtml` (its HTML) or `getElementAttribute` (the
attribute named in `attribute`, then required).

```json
[
  {
    "identifier": "brand",
    "name": "Brand",
    "kind": "singleValue",
    "cssSelector": ".product-brand",
    "extractType": "getElementInnerText",
    "requiredCondition": {"operator": "exists"}
  },
  {
    "identifier": "price",
    "name": "Price",
    "kind": "singleValue",
    "cssSelector": "[itemprop=price]",
    "extractType": "getElementAttribute",
    "attribute": "content"
  },
  {
    "identifier": "tags",
    "name": "Tags",
    "kind": "multiValue",
    "cssSelector": ".tags a",
    "extractType": "getElementInnerText"
  },
  {
    "identifier": "specs",
    "name": "Specs",
    "kind": "arrayOfObjects",
    "containerSelector": ".specs tr",
    "fields": [
      {"key": "label", "cssSelector": "th", "extractType": "getElementInnerText"},
      {"key": "value", "cssSelector": "td", "extractType": "getElementInnerText"}
    ]
  },
  {
    "identifier": "product",
    "name": "Product JSON-LD",
    "kind": "jsonLd",
    "type": "Product"
  }
]
```

With these, a template reads `{{ brand }}`, `{{ price }}`, `{{ tags }}` (a
list), `{{ specs }}` (a list of `{label, value}`) and `{{ product.name }}`.

**`requiredCondition`**, on any extract, keeps the page unchanged when the
value does not meet it: none of the optimization's actions run there.

| `operator` | `value` | Runs the actions when the extracted value... |
|---|---|---|
| `exists` | none | exists |
| `contains` | required | contains `value` |
| `equals` | required | is `value` |
| `regex` | required | matches `value` |

## Items (URL list only)

`data_schema` lists the fields of each item: `identifier` (the variable name in
the templates), `name` (shown in Botify), `type` (`string`, `integer`,
`number` or `boolean`; default `string`) and `required` (default `false`). The
URL is the key of every item: you do not need to add a `url` field.

`entries` gives items at creation: each one has an absolute `url` and a value
for each field, under its identifier. For more than a few dozen URLs, create
the optimization with no entries and push the items from a SQL query (see
`push.md`).

## Examples

The templates are written for Nunjucks, the default. On a Liquid site, write
`| json` where they write `| dump`, and `{% if brand != blank %}` where they
write `{% if brand %}` (see `templates-and-variables.md`).

### URL pattern: a Product JSON-LD, the title, and the brand under the H1

```json
{
  "name": "Product JSON-LD, title and brand - product pages",
  "description": "Product block, title from the H1 and a brand line, on /p/ pages",
  "scope": {
    "combinator": "and",
    "rules": [{"field": "path", "operator": "startsWith", "value": "/p/"}]
  },
  "extracts": [
    {
      "identifier": "brand",
      "name": "Brand",
      "kind": "singleValue",
      "cssSelector": ".product-brand",
      "extractType": "getElementInnerText"
    },
    {
      "identifier": "price",
      "name": "Price",
      "kind": "singleValue",
      "cssSelector": "[itemprop=price]",
      "extractType": "getElementAttribute",
      "attribute": "content"
    }
  ],
  "actions": [
    {
      "actionType": "addStructuredData",
      "transformationType": "jsonLd",
      "actionConfig": {},
      "transformationConfig": {
        "template": "{\"@context\": \"https://schema.org\", \"@type\": \"Product\", \"name\": {{ _currentH1 | dump }}{% if brand %}, \"brand\": {\"@type\": \"Brand\", \"name\": {{ brand | dump }}}{% endif %}{% if price %}, \"offers\": {\"@type\": \"Offer\", \"price\": {{ price | dump }}}{% endif %}}"
      }
    },
    {
      "actionType": "title",
      "transformationType": "template",
      "actionConfig": {"cssSelector": "title", "cssStrategy": "replace"},
      "transformationConfig": {"template": "{% if _currentH1 %}{{ _currentH1 }} | Shop{% endif %}"}
    },
    {
      "actionType": "elementInnerHtml",
      "transformationType": "template",
      "actionConfig": {"cssSelector": "h1", "cssStrategy": "insertAfter"},
      "transformationConfig": {"template": "{% if brand %}<p class=\"pw-brand\">Brand: {{ brand }}</p>{% endif %}"}
    }
  ]
}
```

- The brand line renders empty on a page without `.product-brand`, so that
  page keeps its content there and still gets the JSON-LD block and the title.
  A `requiredCondition` on `brand` would have left the whole page unchanged.
- The JSON-LD leaves out `brand` and `offers` when their value is missing, so
  the block stays valid.
- The `elementInnerHtml` action is last: on a page without an H1 it fails, and
  the two others have already run.

### Whole site: an Organization block

```json
{
  "name": "Organization JSON-LD - whole site",
  "scope": "all",
  "actions": [
    {
      "actionType": "addStructuredData",
      "transformationType": "jsonLd",
      "actionConfig": {},
      "transformationConfig": {
        "template": "{\"@context\": \"https://schema.org\", \"@type\": \"Organization\", \"name\": \"Example Shop\", \"url\": \"https://shop.example.com/\"}"
      }
    }
  ]
}
```

### URL list: a meta description per page

```json
{
  "name": "Meta descriptions - shoe categories",
  "data_schema": [{"identifier": "meta_description", "name": "Meta description"}],
  "entries": [
    {"url": "https://shop.example.com/c/running-shoes", "meta_description": "Running shoes for road and trail, from 40 brands."},
    {"url": "https://shop.example.com/c/hiking-boots", "meta_description": "Waterproof hiking boots for every season."}
  ],
  "actions": [
    {
      "actionType": "description",
      "transformationType": "template",
      "actionConfig": {"cssSelector": "meta[name=description]", "cssStrategy": "replace"},
      "transformationConfig": {"template": "{{ meta_description | safe }}"}
    }
  ]
}
```
