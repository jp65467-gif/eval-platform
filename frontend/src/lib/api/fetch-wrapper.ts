/**
 * Wraps fetch() with automatic Authorization header injection.
 * Handles 401 responses by clearing stale tokens.
 */

import { getToken, logoutUser } from './auth';

export async function authFetch(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  const headers = new Headers(init?.headers);
  const token = getToken();
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  const res = await fetch(input, { ...init, headers });
  if (res.status === 401 && typeof window !== 'undefined') {
    logoutUser();
    const { useRouter } = await import('next/navigation');
    // Only redirect if we have a router context; fall back to hard navigation
    try {
      const router = (window as any).__nextRouter;
      if (router) {
        router.replace('/auth');
        return res;
      }
    } catch {}
    window.location.href = '/auth';
  }
  return res;
}
