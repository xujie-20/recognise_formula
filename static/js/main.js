/* 公式识别前端逻辑 */
(function () {
  "use strict";

  var fileInput = document.getElementById("file-input");
  var pickFile = document.getElementById("pick-file");
  var dropZone = document.getElementById("drop-zone");
  var dropHint = document.getElementById("drop-hint");
  var thumbWrap = document.getElementById("thumb-wrap");
  var thumb = document.getElementById("thumb");
  var clearImage = document.getElementById("clear-image");
  var enhance = document.getElementById("enhance");
  var recognizeBtn = document.getElementById("recognize");

  var resultPanel = document.getElementById("result-panel");
  var preview = document.getElementById("preview");
  var latexInput = document.getElementById("latex");
  var copyBtn = document.getElementById("copy");

  var metaSource = document.getElementById("meta-source");
  var metaConf = document.getElementById("meta-conf");
  var metaTime = document.getElementById("meta-time");
  var metaMsg = document.getElementById("meta-msg");

  var statusBox = document.getElementById("status");

  var currentFile = null;
  var statusTimer = null;
  var copyTimer = null;

  var BTN_IDLE = "识　别";
  var BTN_LOADING = "识别中";

  /* ---------- 状态提示 ---------- */
  function showStatus(text, isError, withDots) {
    if (statusTimer) { clearTimeout(statusTimer); statusTimer = null; }
    statusBox.classList.remove("hide");
    statusBox.innerHTML = withDots
      ? text + '<span class="dots"></span>'
      : text;
    statusBox.hidden = false;
    statusBox.classList.toggle("error", !!isError);
    if (isError) {
      statusTimer = setTimeout(hideStatus, 4000);
    }
  }

  function hideStatus() {
    if (statusBox.hidden) return;
    statusBox.classList.add("hide");
    statusTimer = setTimeout(function () {
      statusBox.hidden = true;
      statusBox.classList.remove("hide");
    }, 260);
  }

  /* ---------- 图片载入 ---------- */
  function setImage(file) {
    if (!file || file.type.indexOf("image/") !== 0) {
      showStatus("请选择图片文件", true);
      return;
    }
    currentFile = file;
    var reader = new FileReader();
    reader.onload = function (e) {
      thumb.src = e.target.result;
      thumbWrap.hidden = false;
      dropHint.style.display = "none";
      recognizeBtn.disabled = false;
    };
    reader.readAsDataURL(file);
  }

  function resetImage() {
    currentFile = null;
    fileInput.value = "";
    thumb.src = "";
    thumbWrap.hidden = true;
    dropHint.style.display = "";
    recognizeBtn.disabled = true;
  }

  pickFile.addEventListener("click", function () { fileInput.click(); });
  dropZone.addEventListener("click", function (e) {
    if (currentFile === null && e.target !== fileInput) fileInput.click();
  });
  fileInput.addEventListener("change", function () {
    if (fileInput.files && fileInput.files[0]) setImage(fileInput.files[0]);
  });
  clearImage.addEventListener("click", function (e) {
    e.stopPropagation();
    resetImage();
  });

  /* 拖放 */
  ["dragenter", "dragover"].forEach(function (name) {
    dropZone.addEventListener(name, function (e) {
      e.preventDefault();
      dropZone.classList.add("dragover");
    });
  });
  ["dragleave", "drop"].forEach(function (name) {
    dropZone.addEventListener(name, function (e) {
      e.preventDefault();
      dropZone.classList.remove("dragover");
    });
  });
  dropZone.addEventListener("drop", function (e) {
    var f = e.dataTransfer.files && e.dataTransfer.files[0];
    if (f) setImage(f);
  });

  /* 粘贴 */
  document.addEventListener("paste", function (e) {
    var items = e.clipboardData && e.clipboardData.items;
    if (!items) return;
    for (var i = 0; i < items.length; i++) {
      if (items[i].type.indexOf("image/") === 0) {
        var f = items[i].getAsFile();
        if (f) {
          setImage(new File([f], "clipboard.png", { type: f.type }));
          e.preventDefault();
        }
        break;
      }
    }
  });

  /* ---------- LaTeX 预览（KaTeX，实时渲染） ---------- */
  function renderPreview() {
    var tex = latexInput.value.trim();
    preview.innerHTML = "";
    if (!tex) {
      preview.innerHTML = '<span class="placeholder">—</span>';
      return;
    }
    try {
      katex.render(tex, preview, {
        displayMode: true,
        throwOnError: false,
        strict: false
      });
    } catch (err) {
      var el = document.createElement("span");
      el.className = "katex-error";
      el.textContent = "渲染失败：" + err.message;
      preview.appendChild(el);
    }
  }

  var renderTimer = null;
  latexInput.addEventListener("input", function () {
    if (renderTimer) clearTimeout(renderTimer);
    renderTimer = setTimeout(renderPreview, 150);
  });

  /* ---------- 复制 ---------- */
  copyBtn.addEventListener("click", function () {
    var text = latexInput.value;
    function done() {
      copyBtn.textContent = "已复制 ✓";
      copyBtn.classList.add("copied");
      if (copyTimer) clearTimeout(copyTimer);
      copyTimer = setTimeout(function () {
        copyBtn.textContent = "复制";
        copyBtn.classList.remove("copied");
      }, 1600);
    }
    function fallback() {
      latexInput.select();
      try { document.execCommand("copy"); done(); }
      catch (e) { showStatus("复制失败", true); }
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else { fallback(); }
  });

  /* ---------- 识别 ---------- */
  function setLoading(loading) {
    recognizeBtn.classList.toggle("loading", loading);
    recognizeBtn.disabled = loading || currentFile === null;
    recognizeBtn.textContent = loading ? BTN_LOADING : BTN_IDLE;
  }

  recognizeBtn.addEventListener("click", function () {
    if (!currentFile) return;

    var fd = new FormData();
    fd.append("image", currentFile);
    fd.append("enhance_handwriting", enhance.checked ? "true" : "false");

    setLoading(true);
    showStatus("识别中，请稍候", false, true);

    fetch("/api/recognize", { method: "POST", body: fd })
      .then(function (resp) {
        return resp.json().then(function (data) {
          if (!resp.ok || !data.ok) {
            throw new Error(data.message || ("请求失败：" + resp.status));
          }
          return data;
        });
      })
      .then(function (data) {
        hideStatus();

        var firstShow = resultPanel.hidden;
        resultPanel.hidden = false;
        if (firstShow) {
          resultPanel.classList.remove("reveal");
          /* 强制重排以重放展开动画 */
          void resultPanel.offsetWidth;
          resultPanel.classList.add("reveal");
        }

        latexInput.value = data.latex || "";
        renderPreview();

        metaSource.textContent = data.source === "local" ? "本地模型"
          : data.source === "online" ? "Mathpix 在线" : "失败";
        metaConf.textContent = (typeof data.confidence === "number")
          ? data.confidence.toFixed(2) : "—";
        metaTime.textContent = (data.elapsed_ms / 1000).toFixed(2) + " s";
        metaMsg.textContent = data.message || "—";

        resultPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
      })
      .catch(function (err) {
        showStatus(err.message || "识别失败", true);
      })
      .finally(function () {
        setLoading(false);
      });
  });
})();
