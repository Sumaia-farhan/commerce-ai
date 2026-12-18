"use client";

import { useRouter } from "next/navigation";

import { Loading } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { ProfileForm } from "@/features/account/profile-form";
import { useRequireAuth } from "@/features/auth/use-require-auth";

export default function AccountPage() {
  const { user, logout } = useRequireAuth();
  const router = useRouter();
  if (!user) return <Loading />;

  return (
    <div className="max-w-md space-y-8">
      <div>
        <h1 className="text-2xl font-semibold">Your account</h1>
        <p className="text-sm text-neutral-600">
          {user.email} · {user.role}
        </p>
      </div>
      <section aria-labelledby="profile-heading" className="space-y-4">
        <h2 id="profile-heading" className="text-lg font-medium">Profile</h2>
        <ProfileForm user={user} />
      </section>
      <section aria-labelledby="session-heading" className="space-y-2">
        <h2 id="session-heading" className="text-lg font-medium">Session</h2>
        <Button
          variant="secondary"
          onClick={async () => {
            await logout();
            router.replace("/");
          }}
        >
          Log out
        </Button>
      </section>
    </div>
  );
}
