import type { CardVariant } from "@/components/ui/card";

/** Editor card styles on grid blocks → kit card variants (slice 018a): "elevated" is the kit's default look. */
export const CARD_VARIANT: Record<"elevated" | "outlined" | "plain", CardVariant> = {
  elevated: "default",
  outlined: "outlined",
  plain: "plain",
};
