export type Role = "customer" | "staff" | "admin";

export type User = {
  id: string;
  email: string;
  fullName: string;
  phone: string | null;
  role: Role;
  status: "active" | "disabled";
  createdAt: string;
};

export type AuthPayload = { accessToken: string; tokenType: "bearer"; expiresIn: number; user: User };

export type PageMeta = { page: number; limit: number; total: number };

export type CategoryNode = {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  parentId: string | null;
  children: CategoryNode[];
};

export type MediaBrief = { url: string; thumbUrl: string; altText: string | null };

export type Media = MediaBrief & {
  id: string;
  productId: string | null;
  width: number;
  height: number;
  status: "staged" | "ready" | "archived";
};

export type ProductStatus = "draft" | "active" | "archived";

export type ProductSummary = {
  id: string;
  title: string;
  slug: string;
  categoryId: string;
  status: ProductStatus;
  featured: boolean;
  priceMinMinor: number | null;
  priceMaxMinor: number | null;
  currency: string;
  inStock: boolean;
  image: MediaBrief | null;
};

export type InventoryInfo = { onHand: number; reserved: number; available: number; lowStockThreshold: number };

export type Variant = {
  id: string;
  productId: string;
  sku: string;
  label: string;
  attributes: { color?: string; size?: string };
  priceMinor: number;
  currency: string;
  imageId: string | null;
  active: boolean;
  available: number;
  inStock: boolean;
  inventory?: InventoryInfo;
};

export type ProductDetail = {
  id: string;
  title: string;
  slug: string;
  description: string;
  categoryId: string;
  tags: string[];
  status: ProductStatus;
  featured: boolean;
  imageIds: string[];
  createdAt: string;
  updatedAt: string;
  archivedAt: string | null;
  category: { id: string; name: string; slug: string } | null;
  images: Media[];
  variants: Variant[];
};

export type CartWarning = "unavailable" | "out_of_stock" | "insufficient_stock";

export type CartLine = {
  variantId: string;
  productId: string | null;
  productTitle: string;
  productSlug: string | null;
  sku: string | null;
  label: string | null;
  attributes: Record<string, string>;
  unitPriceMinor: number;
  quantity: number;
  lineTotalMinor: number;
  available: number;
  warning: CartWarning | null;
  thumbUrl: string | null;
};

export type Cart = {
  version: number;
  items: CartLine[];
  currency: string;
  subtotalMinor: number;
  itemCount: number;
  hasIssues: boolean;
};

export type DeliveryMethod = "delivery" | "pickup";

export type Quote = {
  cartVersion: number;
  deliveryMethod: DeliveryMethod;
  currency: string;
  subtotalMinor: number;
  shippingMinor: number;
  totalMinor: number;
  items: CartLine[];
  quoteToken: string;
  expiresAt: string;
};

export type InventoryRow = {
  variantId: string;
  productId: string;
  productTitle: string;
  productStatus: ProductStatus;
  sku: string;
  label: string;
  active: boolean;
  onHand: number;
  reserved: number;
  available: number;
  lowStockThreshold: number;
  lowStock: boolean;
  updatedAt: string;
};

export type Movement = {
  id: string;
  type: "adjustment" | "reserve" | "release" | "fulfill";
  deltaOnHand: number;
  deltaReserved: number;
  reason: string;
  orderId: string | null;
  actorId: string | null;
  operationId: string;
  createdAt: string;
};
