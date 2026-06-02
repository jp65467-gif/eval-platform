import Link from 'next/link';
import { Card, MetricCard } from '@/components/ui';

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://localhost:8000';

async function fetchRunMetrics(runId: string) {
  try {
    const res = await fetch(`${API_BASE}/api/runs/${runId}/metrics`, { cache: 'no-store' });
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}

async function fetchRunSummary(runId: string) {
  try {
    const res = await fetch(`${API_BASE}/api/runs/${runId}/summary`, { cache: 'no-store' });
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}

export const dynamic = 'force-dynamic';

export default async function RunResultsPage({ params }: { params: { runId: string } }) {
  const [metrics, summary] = await Promise.all([
    fetchRunMetrics(params.runId),
    fetchRunSummary(params.runId),
  ]);

  const criteriaStats = (metrics as { criteria?: Record<string, Record<string, number>> } | null)?.criteria ?? {};
  const overall = (metrics as { overall?: Record<string, number> } | null)?.overall ?? {};
  const insightReport = (summary as { insight_report?: string } | null)?.insight_report ?? '';
  const projectName = (summary as { project_name?: string } | null)?.project_name ?? 'Evaluation run';

  return (
    <div className="mx-auto flex max-w-7xl flex-col gap-6 px-6 py-10">
      <div className="flex items-end justify-between gap-4">
        <div>
          <p className="text-sm uppercase tracking-[0.2em] text-sky-400">Results</p>
          <h1 className="text-4xl font-semibold">{projectName}</h1>
          <p className="mt-1 text-sm text-slate-400">Run ID: {params.runId}</p>
        </div>
        <div className="flex gap-3">
          <a
            href={`${API_BASE}/api/runs/${params.runId}/export/csv`}
            className="rounded-md border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 hover:border-slate-500"
          >
            Export CSV
          </a>
          <a
            href={`${API_BASE}/api/runs/${params.runId}/export/jsonl`}
            className="rounded-md border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 hover:border-slate-500"
          >
            Export JSONL
          </a>
          <a
            href={`${API_BASE}/api/runs/${params.runId}/export/pdf`}
            className="rounded-md bg-sky-500 px-4 py-2 text-sm font-medium text-slate-950"
          >
            Export PDF
          </a>
        </div>
      </div>

      <section className="grid gap-4 md:grid-cols-3">
        <MetricCard label="Human annotations" value={String(overall.human_annotation_count ?? '—')} hint="Total submitted" />
        <MetricCard label="LLM judgements" value={String(overall.llm_judgement_count ?? '—')} hint="Auto-scored items" />
        <MetricCard label="Criteria evaluated" value={String(Object.keys(criteriaStats).length)} hint="Unique criteria" />
      </section>

      {Object.keys(criteriaStats).length > 0 && (
        <Card>
          <h2 className="text-xl font-semibold">Per-criterion breakdown</h2>
          <div className="mt-4 overflow-hidden rounded-lg border border-slate-800">
            <table className="min-w-full divide-y divide-slate-800 text-sm">
              <thead className="bg-slate-950/80 text-left text-slate-400">
                <tr>
                  <th className="px-4 py-3">Criterion</th>
                  <th className="px-4 py-3">Human mean</th>
                  <th className="px-4 py-3">LLM mean</th>
                  <th className="px-4 py-3">Cohen&apos;s κ</th>
                  <th className="px-4 py-3">H-L Spearman</th>
                  <th className="px-4 py-3">Majority vote</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {Object.entries(criteriaStats).map(([name, stats]) => (
                  <tr key={name}>
                    <td className="px-4 py-3 font-medium">{name}</td>
                    <td className="px-4 py-3">{typeof stats.human_mean === 'number' ? stats.human_mean.toFixed(3) : '—'}</td>
                    <td className="px-4 py-3">{typeof stats.llm_mean === 'number' ? stats.llm_mean.toFixed(3) : '—'}</td>
                    <td className="px-4 py-3">{typeof stats.cohens_kappa === 'number' ? stats.cohens_kappa.toFixed(3) : '—'}</td>
                    <td className="px-4 py-3">{typeof stats.human_llm_spearman === 'number' ? stats.human_llm_spearman.toFixed(3) : '—'}</td>
                    <td className="px-4 py-3">{String(stats.majority_vote ?? '—')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {insightReport && (
        <Card>
          <h2 className="text-xl font-semibold">Insight report</h2>
          <p className="mt-4 whitespace-pre-line text-sm leading-6 text-slate-300">{insightReport}</p>
        </Card>
      )}

      {!metrics && (
        <Card>
          <p className="text-slate-400 text-sm">No annotation data yet for this run. Submit annotations to see metrics here.</p>
          <Link href="/dashboard" className="mt-4 inline-block text-sky-400 text-sm hover:underline">← Back to dashboard</Link>
        </Card>
      )}
    </div>
  );
}
