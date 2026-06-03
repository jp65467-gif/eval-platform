import { DemoProject, DemoProjectSchema } from '@/lib/schemas/demo';
import { authFetch } from '@/lib/api/fetch-wrapper';

const FALLBACK_URL = 'http://127.0.0.1:8000';

export async function fetchDemoProject(): Promise<DemoProject> {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? FALLBACK_URL;
  const response = await authFetch(`${baseUrl}/api/demo/project`, { cache: 'no-store' });

  if (!response.ok) {
    throw new Error('Failed to load demo project');
  }

  const payload = await response.json();
  return DemoProjectSchema.parse(payload);
}
