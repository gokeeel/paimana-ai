// Backend risk_tier values are "Red"/"Amber"/"Green"; Badge component tiers are "high"/"medium"/"low".
const TIER_MAP = { Red: 'high', Amber: 'medium', Green: 'low' };

export function toBadgeTier(riskTier) {
  return TIER_MAP[riskTier] || 'medium';
}
