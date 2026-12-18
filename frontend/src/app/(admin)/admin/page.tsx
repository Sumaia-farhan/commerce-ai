import { redirect } from "next/navigation";

// The sales dashboard arrives with orders in Phase 2.
export default function AdminHome() {
  redirect("/admin/products");
}
