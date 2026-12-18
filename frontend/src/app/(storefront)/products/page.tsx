"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Suspense } from "react";

import { EmptyState, ErrorState, Loading, Pagination } from "@/components/shared/states";
import { Input, Label, Select } from "@/components/ui/input";
import { flattenCategories, useCategories } from "@/features/categories/api";
import { type ProductQuery, useProducts } from "@/features/products/api";
import { ProductGrid } from "@/features/products/product-card";

const LIMIT = 12;
const SORTS = ["relevance", "newest", "price_asc", "price_desc"] as const;

const dollarsToCents = (v: string | null) => (v && !Number.isNaN(Number(v)) ? Math.round(Number(v) * 100) : undefined);

function Catalog() {
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const { data: categories } = useCategories();

  const sortParam = params.get("sort");
  const query: ProductQuery = {
    q: params.get("q") || undefined,
    category: params.get("category") || undefined,
    minPrice: dollarsToCents(params.get("min")),
    maxPrice: dollarsToCents(params.get("max")),
    inStock: params.get("inStock") === "1" || undefined,
    sort: SORTS.find((s) => s === sortParam),
    page: Number(params.get("page")) || 1,
    limit: LIMIT,
  };
  const { data, isPending, isError, error, isFetching } = useProducts(query);

  function update(changes: Record<string, string | null>) {
    const next = new URLSearchParams(params.toString());
    for (const [k, v] of Object.entries(changes)) v ? next.set(k, v) : next.delete(k);
    if (!("page" in changes)) next.delete("page"); // new filters start at page 1
    router.replace(`${pathname}?${next.toString()}`, { scroll: false });
  }

  return (
    <div className="grid gap-8 md:grid-cols-[220px_1fr]">
      <aside aria-label="Filters" className="space-y-4">
        <div className="space-y-1">
          <Label htmlFor="f-category">Category</Label>
          <Select id="f-category" value={params.get("category") ?? ""} onChange={(e) => update({ category: e.target.value || null })}>
            <option value="">All categories</option>
            {flattenCategories(categories ?? []).map(({ node, depth }) => (
              <option key={node.id} value={node.slug}>
                {"  ".repeat(depth) + node.name}
              </option>
            ))}
          </Select>
        </div>
        <fieldset className="space-y-1">
          <legend className="text-sm font-medium text-neutral-700">Price (USD)</legend>
          <div className="flex gap-2">
            <Input aria-label="Minimum price" type="number" min={0} placeholder="Min" defaultValue={params.get("min") ?? ""}
              onBlur={(e) => update({ min: e.target.value || null })} />
            <Input aria-label="Maximum price" type="number" min={0} placeholder="Max" defaultValue={params.get("max") ?? ""}
              onBlur={(e) => update({ max: e.target.value || null })} />
          </div>
        </fieldset>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={params.get("inStock") === "1"} onChange={(e) => update({ inStock: e.target.checked ? "1" : null })} />
          In stock only
        </label>
        <div className="space-y-1">
          <Label htmlFor="f-sort">Sort by</Label>
          <Select id="f-sort" value={query.sort ?? ""} onChange={(e) => update({ sort: e.target.value || null })}>
            <option value="">{query.q ? "Best match" : "Newest"}</option>
            <option value="newest">Newest</option>
            <option value="price_asc">Price: low to high</option>
            <option value="price_desc">Price: high to low</option>
          </Select>
        </div>
      </aside>

      <section aria-live="polite" aria-busy={isFetching}>
        <h1 className="mb-4 text-2xl font-semibold">{query.q ? `Results for “${query.q}”` : "All products"}</h1>
        {isPending ? (
          <Loading />
        ) : isError ? (
          <ErrorState error={error} />
        ) : data.data.length === 0 ? (
          <EmptyState title="No products match">Try removing a filter or searching for something else.</EmptyState>
        ) : (
          <>
            <p className="mb-3 text-sm text-neutral-500">{data.meta?.total} products</p>
            <ProductGrid products={data.data} />
            <Pagination page={query.page ?? 1} limit={LIMIT} total={data.meta?.total ?? 0} onPage={(p) => update({ page: String(p) })} />
          </>
        )}
      </section>
    </div>
  );
}

export default function CatalogPage() {
  return (
    <Suspense fallback={<Loading />}>
      <Catalog />
    </Suspense>
  );
}
