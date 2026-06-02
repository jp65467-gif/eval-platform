import Link from 'next/link';

export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-6xl flex-col gap-8 px-6 py-12">
      <div className="space-y-4">
        <p className="text-sm uppercase tracking-[0.2em] text-sky-400">Eval Platform</p>
        <h1 className="text-5xl font-semibold tracking-tight">Hybrid human + AI evaluation, calibration, and annotation.</h1>
        <p className="max-w-3xl text-lg text-slate-300">
          Upload datasets, generate rubrics, route items to LLMs and human annotators, and monitor agreement,
          reliability, and automation-bias drift from one dashboard.
        </p>
      </div>
      <div className="flex gap-4">
        <Link className="rounded-md bg-sky-500 px-4 py-2 font-medium text-slate-950" href="/dashboard">
          Open demo dashboard
        </Link>
        <Link className="rounded-md border border-slate-700 px-4 py-2 font-medium" href="/annotate/demo-token">
          Open annotation preview
        </Link>
      </div>
    </main>
  );
}
