import { z } from 'zod';
import { authFetch } from '@/lib/api/fetch-wrapper';

export const PersistentDatasetSchema = z.object({
  id: z.string(),
  name: z.string(),
  version: z.number(),
  itemCount: z.number(),
  sourceFormat: z.string(),
  sampling: z.string(),
  status: z.string(),
});

export const PersistentRunSchema = z.object({
  id: z.string(),
  name: z.string(),
  status: z.string(),
});

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://127.0.0.1:8000';

export async function fetchPersistentDatasets() {
  const response = await authFetch(`${API_BASE}/api/datasets`, { cache: 'no-store' });
  if (!response.ok) throw new Error('Failed to load datasets');
  const body = await response.json();
  return z.array(PersistentDatasetSchema).parse(body.items ?? []);
}

export async function fetchPersistentRuns() {
  const response = await authFetch(`${API_BASE}/api/runs`, { cache: 'no-store' });
  if (!response.ok) throw new Error('Failed to load runs');
  const body = await response.json();
  return z.array(PersistentRunSchema).parse(body.items ?? []);
}

export async function bootstrapDemoState() {
  const response = await authFetch(`${API_BASE}/api/demo/bootstrap`, { method: 'POST' });
  if (!response.ok) throw new Error('Failed to bootstrap demo state');
  return response.json();
}
