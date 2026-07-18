/* 背景特效：公式流动层
 * 若干公式从页面底部缓缓升起，流动过程中
 * 在「LaTeX 源码」与「KaTeX 渲染预览」之间周期性交叉渐变。
 * 低透明度 + 冷色调，不干扰阅读；尊重 prefers-reduced-motion。
 */
(function () {
  "use strict";

  if (typeof katex === "undefined") return;

  var layer = document.getElementById("fx-layer");
  if (!layer) return;

  /* 背景动效开关：默认开启，用户可在页脚关闭（记忆在 localStorage）。
   * 注意：Windows「动画效果」关闭时浏览器会上报 prefers-reduced-motion，
   * 这里不做硬禁用，把选择权交给页面上的显式开关。 */
  var STORAGE_KEY = "fx-enabled";
  function fxEnabled() {
    var v = null;
    try { v = localStorage.getItem(STORAGE_KEY); } catch (e) { return true; }
    return v === null ? true : v === "1";
  }

  var toggle = document.getElementById("fx-toggle");
  if (toggle) {
    toggle.textContent = fxEnabled() ? "背景动效：开" : "背景动效：关";
    toggle.addEventListener("click", function () {
      try { localStorage.setItem(STORAGE_KEY, fxEnabled() ? "0" : "1"); } catch (e) {}
      location.reload();
    });
  }

  if (!fxEnabled()) return;

  var FORMULAS = [
    "e^{i\\pi}+1=0",
    "x=\\frac{-b\\pm\\sqrt{b^{2}-4ac}}{2a}",
    "\\int_{0}^{\\infty}e^{-x^{2}}\\,dx=\\frac{\\sqrt{\\pi}}{2}",
    "\\sum_{n=1}^{\\infty}\\frac{1}{n^{2}}=\\frac{\\pi^{2}}{6}",
    "i\\hbar\\frac{\\partial}{\\partial t}\\Psi=\\hat{H}\\Psi",
    "E=mc^{2}",
    "\\nabla\\cdot\\mathbf{E}=\\frac{\\rho}{\\varepsilon_{0}}",
    "\\hat{f}(\\xi)=\\int_{-\\infty}^{\\infty}f(x)\\,e^{-2\\pi ix\\xi}\\,dx",
    "\\binom{n}{k}=\\frac{n!}{k!\\,(n-k)!}",
    "e^{x}=\\sum_{n=0}^{\\infty}\\frac{x^{n}}{n!}",
    "a^{2}+b^{2}=c^{2}",
    "\\lim_{n\\to\\infty}\\left(1+\\tfrac{1}{n}\\right)^{n}=e",
    "\\oint_{C}\\mathbf{F}\\cdot d\\mathbf{r}=\\iint_{S}(\\nabla\\times\\mathbf{F})\\cdot d\\mathbf{S}",
    "\\frac{\\partial^{2}u}{\\partial t^{2}}=c^{2}\\nabla^{2}u"
  ];

  var COUNT = window.innerWidth < 720 ? 8 : 14;

  function rand(min, max) { return min + Math.random() * (max - min); }

  /* 洗牌后取前 COUNT 个，避免重复公式扎堆 */
  var pool = FORMULAS.slice();
  for (var i = pool.length - 1; i > 0; i--) {
    var j = Math.floor(Math.random() * (i + 1));
    var t = pool[i]; pool[i] = pool[j]; pool[j] = t;
  }

  function scheduleMorph(item) {
    setTimeout(function () {
      item.classList.toggle("show-formula");
      scheduleMorph(item);
    }, rand(2400, 6800));
  }

  for (var n = 0; n < COUNT; n++) {
    var tex = pool[n % pool.length];

    var item = document.createElement("div");
    item.className = "fx-item";

    var inner = document.createElement("div");
    inner.className = "fx-inner";

    var code = document.createElement("span");
    code.className = "fx-code";
    code.textContent = tex;

    var formula = document.createElement("span");
    formula.className = "fx-formula";
    try {
      katex.render(tex, formula, { displayMode: false, throwOnError: true, strict: false });
    } catch (e) {
      formula.textContent = tex;
    }

    inner.appendChild(code);
    inner.appendChild(formula);
    item.appendChild(inner);

    /* 尺寸即景深：小的更远、更淡、略糊 */
    var size = rand(13, 30);
    var depth = (size - 13) / 17;
    var opacity = 0.09 + depth * 0.1;

    item.style.left = rand(2, 88).toFixed(1) + "vw";
    item.style.fontSize = size.toFixed(1) + "px";
    item.style.setProperty("--fx-opacity", opacity.toFixed(3));
    item.style.animationDuration = rand(42, 80).toFixed(1) + "s";
    item.style.animationDelay = (-rand(0, 75)).toFixed(1) + "s";

    inner.style.animationDuration = rand(4, 9).toFixed(1) + "s";
    if (depth < 0.45) inner.style.filter = "blur(0.6px)";

    /* 约四成初始即为渲染态，让画面立刻有层次 */
    if (Math.random() < 0.4) item.classList.add("show-formula");

    layer.appendChild(item);

    /* 超长公式向左收，避免溢出屏幕右缘被截断 */
    var vw = window.innerWidth;
    var need = inner.offsetWidth + 40;
    var leftPx = parseFloat(item.style.left) / 100 * vw;
    if (leftPx + need > vw) {
      item.style.left = Math.max(0, (vw - need) / vw * 100).toFixed(1) + "vw";
    }

    scheduleMorph(item);
  }
})();
