// Fruity Mods site: one view at a time, picked by the address's #hash. Without this script every section shows, stacked.
(() => {
  const views = [...document.querySelectorAll(".view")];
  const links = [...document.querySelectorAll(".chain a")];
  const ids = views.map((view) => view.id);
  const pager = document.querySelector(".pager");
  const baseTitle = document.title;
  let loaded = false;
  const current = () => Math.max(ids.indexOf(location.hash.slice(1)), 0);

  function show() {
    if (location.hash === "#main") return;  // the skip link
    const at = current();
    views.forEach((view, i) => view.classList.toggle("active", i === at));
    links.forEach((link, i) => {
      if (i === at) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
      link.parentElement.classList.toggle("done", i < at);
    });
    document.title = at ? `${links[at].textContent} · Fruity Mods` : baseTitle;
    for (const [selector, to, arrow] of [[".prev", at - 1, "← "], [".next", at + 1, " →"]]) {
      const link = pager.querySelector(selector);
      link.hidden = !links[to];
      if (!links[to]) continue;
      link.href = `#${ids[to]}`;
      link.textContent = to < at ? arrow + links[to].textContent : links[to].textContent + arrow;
    }
    pager.querySelector(".count").textContent = `${at + 1} / ${ids.length}`;
    links[at].scrollIntoView({ block: "nearest", inline: "center" });
    if (loaded) {
      scrollTo(0, 0);
      views[at].querySelector("h1, h2").focus({ preventScroll: true });
    }
    loaded = true;
  }
  addEventListener("hashchange", show);
  show();

  // Left and right walk the chain, unless the focus is somewhere that uses those keys itself.
  addEventListener("keydown", (event) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!step || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    if (event.target.closest("[role=tablist], pre, code, input, textarea")) return;
    const to = ids[current() + step];  // from the address, so a held key doesn't wait for the view to change
    if (to) location.hash = to;
  });

  // Tabs: click or arrow keys pick one; the root's data-active lets the CSS follow (the Launch diagram does).
  for (const root of document.querySelectorAll("[data-tabs]")) {
    const tabs = [...root.querySelectorAll("[role=tab]")];
    const panels = tabs.map((tab) => document.getElementById(tab.getAttribute("aria-controls")));
    root.pick = (at, focus) => {
      tabs.forEach((tab, i) => {
        tab.setAttribute("aria-selected", i === at);
        tab.tabIndex = i === at ? 0 : -1;
        panels[i].hidden = i !== at;
      });
      root.dataset.active = at;
      if (focus) tabs[at].focus();
    };
    tabs.forEach((tab, i) => {
      tab.addEventListener("click", () => root.pick(i));
      tab.addEventListener("keydown", (event) => {
        const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
        if (step) root.pick((i + step + tabs.length) % tabs.length, true);
        else if (event.key === "Home") root.pick(0, true);
        else if (event.key === "End") root.pick(tabs.length - 1, true);
        else return;
        event.preventDefault();
      });
    });
    root.pick(0);
  }

  // Play walks the Launch steps once; any press on a step stops it.
  const boot = document.querySelector(".boot");
  const play = boot.querySelector(".play");
  const last = boot.querySelectorAll("[role=tab]").length - 1;
  let timer = 0;
  const stop = () => {
    clearInterval(timer);
    timer = 0;
    play.textContent = "Play";
  };
  play.addEventListener("click", () => {
    if (timer) return stop();
    boot.pick(0);
    play.textContent = "Stop";
    timer = setInterval(() => {
      boot.pick(+boot.dataset.active + 1);
      if (+boot.dataset.active === last) stop();
    }, 2600);
  });
  boot.querySelector("[role=tablist]").addEventListener("click", stop);
  boot.querySelector("[role=tablist]").addEventListener("keydown", stop);

  for (const button of document.querySelectorAll(".copy")) {
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(button.previousElementSibling.textContent);
        button.textContent = "Copied";
      } catch {
        button.textContent = "Select it";
      }
      setTimeout(() => (button.textContent = "Copy"), 1600);
    });
  }
})();
