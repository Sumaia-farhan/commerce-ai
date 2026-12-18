"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Input } from "@/components/ui/input";
import { useCart } from "@/features/cart/api";
import { isStaffRole, useAuth } from "@/providers/auth-provider";

export function SiteHeader() {
  const { user, ready } = useAuth();
  const { data: cart } = useCart();
  const router = useRouter();
  const [q, setQ] = useState("");

  return (
    <header className="border-b border-neutral-200 bg-white">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-4 px-4 py-3">
        <Link href="/" className="text-lg font-semibold">
          CommerceAI
        </Link>
        <nav aria-label="Main" className="flex gap-4 text-sm">
          <Link href="/products" className="hover:underline">
            Shop
          </Link>
          {isStaffRole(user) && (
            <Link href="/admin/products" className="hover:underline">
              Admin
            </Link>
          )}
        </nav>
        <form
          role="search"
          className="ml-auto w-full max-w-xs"
          onSubmit={(e) => {
            e.preventDefault();
            router.push(`/products?q=${encodeURIComponent(q.trim())}`);
          }}
        >
          <label htmlFor="site-search" className="sr-only">
            Search products
          </label>
          <Input id="site-search" type="search" placeholder="Search products" value={q} onChange={(e) => setQ(e.target.value)} />
        </form>
        <div className="flex items-center gap-4 text-sm">
          {user?.role === "customer" && (
            <Link href="/cart" className="hover:underline">
              Cart{cart && cart.itemCount > 0 ? ` (${cart.itemCount})` : ""}
            </Link>
          )}
          {!ready ? null : user ? (
            <Link href="/account" className="hover:underline">
              {user.fullName}
            </Link>
          ) : (
            <>
              <Link href="/login" className="hover:underline">
                Log in
              </Link>
              <Link href="/register" className="rounded-md bg-neutral-900 px-3 py-1.5 text-white hover:bg-neutral-700">
                Sign up
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

export function StoreLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-6xl px-4 py-8">{children}</main>
    </>
  );
}
