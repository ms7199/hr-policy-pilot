// Runs before first paint so a saved theme never flashes the wrong colours.
// Must use the same storage key as src/theme/ThemeProvider.tsx.
(function () {
  try {
    var saved = localStorage.getItem("pp-theme");
    if (saved === "light" || saved === "dark") document.documentElement.dataset.theme = saved;
  } catch {
    // Storage can be blocked (private mode); the system theme still applies.
  }
})();
