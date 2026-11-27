// Sample checkout module integrating Flagsmith
import { isFeatureEnabled, getFeatureValue } from "../types/flags";

export function processCheckout(userId: string, cartTotal: number) {
  // Valid flag (defined in Flagsmith)
  if (isFeatureEnabled("new_checkout_flow")) {
    console.log("Using modern 1-click checkout flow for user:", userId);
  }

  // Ghost flag (missing in Flagsmith - will be caught by lens audit!)
  // @ts-ignore
  if (flagsmith.isFeatureEnabled("legacy_sms_verification_gate")) {
    console.log("Triggering legacy SMS verification");
  }
}
