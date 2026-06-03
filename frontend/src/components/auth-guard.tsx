'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { isLoggedIn, getToken } from '@/lib/api/auth';

/** Redirects to /auth if no valid session token is present. */
export function AuthGuard({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!isLoggedIn()) {
      router.replace('/auth');
    } else {
      setReady(true);
    }
  }, [router]);

  if (!ready) {
    return (
      <div className="flex min-h-screen items-center justify-center text-sm text-slate-400">
        Checking session…
      </div>
    );
  }
  return <>{children}</>;
}

/** Returns the bearer token for server-side or client-side use. */
export function useToken(): string | null {
  const [token, setToken] = useState<string | null>(null);
  useEffect(() => { setToken(getToken()); }, []);
  return token;
}
