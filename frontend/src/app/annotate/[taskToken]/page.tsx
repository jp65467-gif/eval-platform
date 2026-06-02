import { AnnotationWorkbench } from '@/features/annotation/annotation-workbench';
import { fetchAnnotationTask } from '@/lib/api/annotation';

export default async function AnnotationPage({ params }: { params: { taskToken: string } }) {
  const task = await fetchAnnotationTask(params.taskToken);
  return <AnnotationWorkbench task={task} />;
}
