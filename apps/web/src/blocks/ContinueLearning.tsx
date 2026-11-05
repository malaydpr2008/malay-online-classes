import { ContinueRow } from "@/components/courses/ContinueRow";
import type { BlockProps } from "./types";

/** #34 Continue learning. Nothing for Visitors: the frame collapses while the row is hidden (globals.css). */
export function ContinueLearning({ value, id }: BlockProps<"continue_learning">) {
  return <ContinueRow heading={value.heading} id={`continue-learning-${id}`} />;
}
