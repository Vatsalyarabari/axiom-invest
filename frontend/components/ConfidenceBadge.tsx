import { Badge } from "@/components/ui/badge";

// Spec 6.3 confidence floor display rules.
export function ConfidenceBadge({ confidence }: { confidence: "high" | "medium" | "low" | string }) {
  if (confidence === "high") return null; // shown normally, no badge needed
  if (confidence === "medium") return <Badge variant="warning">Moderate confidence</Badge>;
  if (confidence === "low") return <Badge variant="danger">Low confidence — treat as hypothesis</Badge>;
  return null;
}
