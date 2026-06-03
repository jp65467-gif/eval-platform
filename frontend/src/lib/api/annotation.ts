import { z } from 'zod';
import { authFetch } from '@/lib/api/fetch-wrapper';

export const AnnotationTaskSchema = z.object({
  task_token: z.string(),
  item: z.object({
    id: z.string(),
    input: z.string(),
    output: z.string(),
    reference: z.string(),
    metadata: z.record(z.any()),
    trace: z.record(z.any()),
  }),
  criteria: z.array(
    z.object({
      criterionId: z.string(),
      criterionName: z.string(),
      presentationMode: z.enum(['pre_fill', 'commit_first', 'blind']),
      llmSuggestedScore: z.string().nullable(),
      llmConfidence: z.number().nullable(),
      humanInitialScore: z.string().nullable(),
      humanFinalScore: z.string().nullable(),
      acceptRationale: z.string().nullable(),
      edited: z.boolean(),
      timeMs: z.number(),
    }),
  ),
  guideline: z.object({
    markdown: z.string(),
    dos: z.array(z.string()),
    donts: z.array(z.string()),
    pitfalls: z.array(z.string()),
    calibration_examples: z.array(z.any()),
  }),
  submitted: z.boolean(),
});

export type AnnotationTask = z.infer<typeof AnnotationTaskSchema>;

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://127.0.0.1:8000';

export async function fetchAnnotationTask(taskToken: string): Promise<AnnotationTask> {
  const response = await authFetch(`${API_BASE}/api/annotation/tasks/${taskToken}`, { cache: 'no-store' });
  if (!response.ok) {
    throw new Error('Failed to load annotation task');
  }
  return AnnotationTaskSchema.parse(await response.json());
}

export async function submitAnnotationTask(taskToken: string, criteria: AnnotationTask['criteria']): Promise<{ submitted: boolean }> {
  const response = await authFetch(`${API_BASE}/api/annotation/tasks/${taskToken}/submit`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ task_token: taskToken, criteria }),
  });
  if (!response.ok) {
    throw new Error('Failed to submit annotation task');
  }
  return response.json();
}
