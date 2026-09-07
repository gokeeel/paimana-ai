// Project history's risk_score is null for months with no computed score (only the
// latest snapshot month typically has one). Trims to the real (non-null) trailing run
// so charts never imply a score existed when it didn't.
export function realRiskScoreSeries(history) {
  if (!history?.months?.length) return { months: [], scores: [] };
  const months = [];
  const scores = [];
  history.months.forEach((m, i) => {
    const v = history.risk_score[i];
    if (v !== null && v !== undefined) {
      months.push(m);
      scores.push(v);
    }
  });
  return { months, scores };
}
