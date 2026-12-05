
document.addEventListener("DOMContentLoaded", () => {
  if (!window.CRICKET_AUTO_REFRESH) return;

  async function updateLiveScores() {
    try {
      const response = await fetch("/api/matches", {
        cache: "no-store"
      });

      if (!response.ok) return;

      const result = await response.json();
      const matches = result.matches || [];

      document.querySelectorAll("[data-match-id]").forEach(card => {
        const match = matches.find(
          item => String(item.id) === card.dataset.matchId
        );

        if (!match) return;

        const status = card.querySelector("[data-match-status]");

        if (status) {
          status.textContent = match.status || "Status unavailable";
        }

        const scores = match.score || [];

        card.querySelectorAll("[data-team-score]").forEach(element => {
          const index = Number(element.dataset.teamScore);
          const score = scores[index];

          element.textContent = score
            ? `${score.r ?? 0}/${score.w ?? 0} (${score.o ?? 0} ov)`
            : "—";
        });
      });
    } catch (error) {
      console.error("Unable to refresh cricket scores:", error);
    }
  }

  // Refresh every 15 minutes to respect the free API quota.
  updateLiveScores();
  window.setInterval(updateLiveScores, 15 * 60 * 1000);
});
