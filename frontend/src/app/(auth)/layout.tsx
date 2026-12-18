import { SiteHeader } from "@/components/layouts/site-header";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <SiteHeader />
      <main className="mx-auto max-w-sm px-4 py-12">{children}</main>
    </>
  );
}
