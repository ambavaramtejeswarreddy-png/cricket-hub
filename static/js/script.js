document.addEventListener("DOMContentLoaded", () => {
  // The free provider plan has a daily request quota. Keep automatic refresh conservative.
  if (window.CRICKET_AUTO_REFRESH) {
    window.setInterval(() => window.location.reload(), 15 * 60 * 1000);
  }
});
