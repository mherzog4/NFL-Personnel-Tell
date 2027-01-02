import { useEffect } from "react";
import { observeLandingSections } from "./analytics";

export function useLandingMeasure(): void {
  useEffect(() => observeLandingSections(), []);
}
