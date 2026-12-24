// Sends the frontend's /api calls to Python through Streamlit's component protocol.
(() => {
  const send = (type, data) => parent.postMessage({ isStreamlitMessage: true, type, ...data }, "*");
  const real = window.fetch.bind(window), queue = [], session = Math.random().toString(36).slice(2);
  let current, count = 0, ready = false;
  const next = () => {
    if (!ready || current || !queue.length) return;
    current = queue.shift();
    send("streamlit:setComponentValue", { value: current.request, dataType: "json" });
  };
  const dataUrl = file => new Promise((done, fail) => {
    const r = new FileReader(); r.onload = () => done(r.result); r.onerror = fail; r.readAsDataURL(file);
  });
  window.fetch = async (url, opt = {}) => {
    if (typeof url !== "string" || !url.startsWith("/api/")) return real(url, opt);
    const request = { id: `${session}-${++count}`, url, method: opt.method || "GET" };
    const file = opt.body?.get?.("file");
    if (file) { request.name = file.name; request.data = (await dataUrl(file)).split(",")[1]; }
    return new Promise(resolve => { queue.push({ request, resolve }); next(); });
  };
  addEventListener("message", e => {
    if (e.data.type !== "streamlit:render") return;
    ready = true;
    const res = e.data.args.response;
    if (current && res && res.id === current.request.id) {
      current.resolve(new Response(res.body, { status: res.status }));
      current = null;
    }
    next();
  });
  addEventListener("click", async e => {
    if (!e.target.closest('a[href="/api/export"]')) return;
    e.preventDefault();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await (await fetch("/api/export")).blob());
    a.download = "scans.csv"; a.click();
  });
  addEventListener("hashchange", () => document.querySelector("main").scrollTo(0, 0));
  send("streamlit:componentReady", { apiVersion: 1 });
})();
