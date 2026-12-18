"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { SiteHeader } from "@/components/layouts/site-header";
import { EmptyState, Loading } from "@/components/shared/states";
import { useRequireAuth } from "@/features/auth/use-require-auth";
import { cn } from "@/lib/utils";
import { isStaffRole } from "@/providers/auth-provider";

const NAV = [
  { href: "/admin/products", label: "Products" },
  { href: "/admin/inventory", label: "Inventory" },
];

export function AdminShell({ children }: { children: React.ReactNode }) {
  const { user } = useRequireAuth();
  const pathname = usePathname();

  return (
    <>
      <SiteHeader />
      <div className="mx-auto grid max-w-7xl gap-6 px-4 py-6 md:grid-cols-[180px_1fr]">
        <nav aria-label="Admin" className="flex gap-2 md:flex-col">
          {NAV.map((item) => {
            const current = pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={current ? "page" : undefined}
                className={cn("rounded-md px-3 py-2 text-sm", current ? "bg-neutral-900 text-white" : "hover:bg-neutral-100")}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
        <main>
          {!user ? (
            <Loading />
          ) : isStaffRole(user) ? (
            children
          ) : (
            <EmptyState title="Staff access only">This area is for store staff.</EmptyState>
          )}
        </main>
      </div>
    </>
  );
}
