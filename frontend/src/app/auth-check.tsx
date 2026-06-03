'use client';

import { useEffect, useState } from 'react';
import { isLoggedIn } from '@/lib/api/auth';

export function AuthCheck({ loggedIn, loggedOut }: { loggedIn: React.ReactNode; loggedOut: React.ReactNode }) {
  const [logged, setLogged] = useState(false);
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setLogged(isLoggedIn());
    setMounted(true);
  }, []);
  if (!mounted) return <div className="h-10" />;
  return <>{logged ? loggedIn : loggedOut}</>;
}
