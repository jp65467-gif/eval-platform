import { bootstrapDemoState, fetchPersistentDatasets, fetchPersistentRuns } from '@/lib/api/dashboard';
import { fetchDemoProject } from '@/lib/api/demo';
import { DashboardView } from '@/features/dashboard/dashboard-view';
import { AuthGuard } from '@/components/auth-guard';

export const dynamic = 'force-dynamic';

export default async function DashboardPage() {
  await bootstrapDemoState();
  const [project, datasets, runs] = await Promise.all([
    fetchDemoProject(),
    fetchPersistentDatasets(),
    fetchPersistentRuns(),
  ]);

  const hydratedProject = {
    ...project,
    datasets: datasets.length > 0 ? datasets : project.datasets,
    runSummary: {
      ...project.runSummary,
      humanRoutedItems: project.runSummary.humanRoutedItems,
    },
    persistentRuns: runs,
  };

  return (
    <AuthGuard>
      <DashboardView project={hydratedProject as typeof project & { persistentRuns: typeof runs }} />
    </AuthGuard>
  );
}
