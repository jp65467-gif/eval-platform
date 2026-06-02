import { z } from 'zod';

export const CriterionSchema = z.object({
  id: z.string(),
  name: z.string(),
  objective: z.boolean(),
  scale: z.string(),
  defaultMode: z.enum(['pre_fill', 'commit_first', 'blind']),
});

export const DemoProjectSchema = z.object({
  projectName: z.string(),
  datasetName: z.string(),
  rubricName: z.string(),
  criteria: z.array(CriterionSchema),
  guideline: z.object({
    markdown: z.string(),
    dos: z.array(z.string()),
    donts: z.array(z.string()),
    pitfalls: z.array(z.string()),
    calibration_examples: z.array(
      z.object({
        input: z.string(),
        output: z.string(),
        gold_label: z.string(),
        explanation: z.string(),
      }),
    ),
  }),
  datasets: z.array(
    z.object({
      id: z.string(),
      name: z.string(),
      version: z.number(),
      itemCount: z.number(),
      sourceFormat: z.string(),
      sampling: z.string(),
      status: z.string(),
    }),
  ),
  metrics: z.object({
    interRaterReliability: z.number(),
    spearman: z.number(),
    cohenKappa: z.number(),
    prefillBlindDrift: z.number(),
    editRateFloorAlert: z.boolean(),
  }),
  runSummary: z.object({
    totalItems: z.number(),
    llmOnlyItems: z.number(),
    humanRoutedItems: z.number(),
    agreement: z.number(),
    automationBiasAlert: z.boolean(),
  }),
  judgements: z.array(z.object({
    item_id: z.string(),
    judgement: z.object({
      criteria: z.array(z.object({
        criterion_name: z.string(),
        score: z.union([z.string(), z.number(), z.boolean()]),
        evidence: z.string(),
        confidence: z.number(),
        failed: z.boolean(),
      })),
      overall_confidence: z.number(),
      summary: z.string(),
    }),
    routing: z.object({
      route_to_human: z.boolean(),
      human_review_tier: z.string(),
      routing_reasons: z.array(z.string()),
      criterion_modes: z.record(z.string()),
    }),
    metadata: z.record(z.any()),
  })),
  insightReport: z.string(),
  annotationPreview: z.array(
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
  items: z.array(z.object({
    id: z.string(),
    input: z.string(),
    output: z.string(),
    reference: z.string(),
    metadata: z.record(z.any()),
    trace: z.record(z.any()),
  })),
  persistentRuns: z.array(z.object({
    id: z.string(),
    name: z.string(),
    status: z.string(),
  })).optional(),
});

export type DemoProject = z.infer<typeof DemoProjectSchema>;
