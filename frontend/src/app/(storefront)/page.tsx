"use client";

import Link from "next/link";

import { EmptyState, ErrorState, Loading } from "@/components/shared/states";
import { useCategories } from "@/features/categories/api";
import { useProducts } from "@/features/products/api";
import { ProductGrid } from "@/features/products/product-card";

function Section({ title, featured }: { title: string; featured?: boolean }) {
  const { data, isPending, isError, error } = useProducts({ featured, sort: "newest", limit: 8 });
  return (
    <section className="space-y-4">
      <h2 className="text-xl font-semibold">{title}</h2>
      {isPending ? <Loading /> : isError ? <ErrorState error={error} /> : data.data.length ? <ProductGrid products={data.data} /> : <EmptyState title="Nothing here yet" />}
    </section>
  );
}

export default function HomePage() {
  const { data: categories } = useCategories();
  return (
    <div className="space-y-10">
      <section className="rounded-xl bg-neutral-900 px-6 py-12 text-white">
        <h1 className="text-3xl font-semibold">Find what fits.</h1>
        <p className="mt-2 text-neutral-300">Browse the catalog, compare options and order with cash on delivery.</p>
        <Link href="/products" className="mt-6 inline-block rounded-md bg-white px-4 py-2 text-sm font-medium text-neutral-900">
          Shop all products
        </Link>
      </section>
      {categories && categories.length > 0 && (
        <nav aria-label="Categories" className="flex flex-wrap gap-2">
          {categories.map((c) => (
            <Link key={c.id} href={`/products?category=${c.slug}`} className="rounded-full border border-neutral-300 bg-white px-3 py-1 text-sm hover:bg-neutral-100">
              {c.name}
            </Link>
          ))}
        </nav>
      )}
      <Section title="Featured" featured />
      <Section title="New arrivals" />
    </div>
  );
}
