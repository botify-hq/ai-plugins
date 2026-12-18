# Pushing items

A URL-list optimization changes the URLs of its items. Each item is a URL with
a value for each field of the optimization's `data_schema`.
`pageworkers_push_items_to_optimization` fills the items from a SQL query.

## Arguments

| Argument | What it is |
|---|---|
| `module_id` | the optimization's stable ID: `module.stableId` in the result of `pageworkers_get_or_create_optimization` |
| `query` | a BigQuery SQL query on the project's tables, prefixed with `catalog.` (for example `catalog.crawl_pages_20251201`). See the `botify-tables-sql` skill to write it |

## What the query returns

- A column `url` holding absolute URLs, as the pages have them: protocol, host,
  path and query string.
- A column for each field of `data_schema`, named like its `identifier`.

Then:

- A field the query does not return is pushed empty on every item.
- A column that is not a field is ignored. An optimization without fields
  takes the `url` column alone.
- A list or an object is pushed as its JSON text.
- A query with no `url` column is refused, and so is a query that returns none
  of the fields of an optimization that has some. Nothing is pushed.
- A query that returns no row is refused. Nothing is pushed.

```sql
SELECT url, intro_html
FROM catalog.category_intros
WHERE intro_html IS NOT NULL
```

## What a push replaces

**A push replaces every item of the optimization's draft**, the items of every
earlier push and the `entries` given at creation included. To add URLs, push a
query that returns the old URLs and the new ones.

Two pushes to the same optimization keep only the items of the last one. An
optimization is found by its name, so two jobs that use the same name push into
the same draft.

## Refusals

- **The optimization has a URL pattern or the whole site as its scope.** It has
  no items: its pages and values come from the scope and the extracts. Change
  its templates or extracts in Botify instead.
- **The optimization's fields changed during the push.** Someone edited the
  draft while the query ran. Push again.

## After the push

The result gives `row_count`, the number of items pushed. The items go to the
draft: the site does not change until the user reviews the optimization and
publishes it in Botify. Give the user the optimization's link and say so.

The query's compute time is billed with the push: select only the URLs to push.
When you build a Botify workflow that pushes, push only in its full run, as the
`botify-workflows` skill explains.
