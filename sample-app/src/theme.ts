// Theme engine with legacy feature flag
import { isFeatureEnabled } from "../types/flags";

export function getAppTheme() {
  // Dead flag: enabled 100% across all environments, candidate for retirement!
  if (isFeatureEnabled("dark_mode_theme")) {
    return "dark";
  }
  return "light";
}
