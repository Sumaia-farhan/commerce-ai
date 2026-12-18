import Link from "next/link";

import { mediaUrl } from "@/lib/api";
import { formatPriceRange } from "@/lib/format";
import type { ProductSummary } from "@/types/api";

export function ProductCard({ product }: { product: ProductSummary }) {
  return (
    <Link
      href={`/products/${product.slug}`}
      className="group block overflow-hidden rounded-lg border border-neutral-200 bg-white transition hover:shadow-md focus-visible:outline-2 focus-visible:outline-neutral-900"
    >
      <div className="aspect-square bg-neutral-100">
        {product.image ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={mediaUrl(product.image.thumbUrl)} alt={product.image.altText ?? product.title} className="h-full w-full object-cover" loading="lazy" />
        ) : (
          <div className="flex h-full items-center justify-center text-sm text-neutral-400">No image</div>
        )}
      </div>
      <div className="space-y-1 p-3">
        <h3 className="line-clamp-2 text-sm font-medium group-hover:underline">{product.title}</h3>
        <p className="text-sm">{formatPriceRange(product.priceMinMinor, product.priceMaxMinor, product.currency)}</p>
        {!product.inStock && <p className="text-xs font-medium text-red-600">Out of stock</p>}
      </div>
    </Link>
  );
}

export function ProductGrid({ products }: { products: ProductSummary[] }) {
  return (
    <ul className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
      {products.map((p) => (
        <li key={p.id}>
          <ProductCard product={p} />
        </li>
      ))}
    </ul>
  );
}
