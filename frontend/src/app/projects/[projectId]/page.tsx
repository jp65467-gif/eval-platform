import { DatasetUploader } from '@/features/datasets/dataset-uploader';
import { RubricEditor } from '@/features/rubrics/rubric-editor';
import { EvalRunManager } from '@/features/runs/eval-run-manager';

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://localhost:8000';

async function fetchDatasets() {
  try {
    const res = await fetch(`${API_BASE}/api/datasets`, { cache: 'no-store' });
    if (!res.ok) return [];
    const data = await res.json() as { items: unknown[] };
    return data.items ?? [];
  } catch {
    return [];
  }
}

async function fetchRubrics() {
  try {
    const res = await fetch(`${API_BASE}/api/rubrics`, { cache: 'no-store' });
    if (!res.ok) return [];
    const data = await res.json() as { items: unknown[] };
    return data.items ?? [];
  } catch {
    return [];
  }
}

export const dynamic = 'force-dynamic';

export default async function ProjectPage({ params }: { params: { projectId: string } }) {
  const [datasets, rubrics] = await Promise.all([fetchDatasets(), fetchRubrics()]);

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-8 px-6 py-10">
      <div>
        <p className="text-sm uppercase tracking-[0.2em] text-sky-400">Project</p>
        <h1 className="text-4xl font-semibold">Evaluation setup</h1>
        <p className="mt-2 text-slate-400">Upload datasets, generate rubrics, and launch evaluation runs.</p>
      </div>

      <DatasetUploader projectId={params.projectId} />
      <RubricEditor projectId={params.projectId} />
      <EvalRunManager
        projectId={params.projectId}
        datasets={datasets as Parameters<typeof EvalRunManager>[0]['datasets']}
        rubrics={rubrics as Parameters<typeof EvalRunManager>[0]['rubrics']}
      />
    </div>
  );
}
