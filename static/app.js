(function () {
  "use strict";

  if (window.__contestRadarBooted) {
    return;
  }
  window.__contestRadarBooted = true;

  var core = window.ContestRadarCore;

  var state = {
    mode: "api",
    catalog: [],
    meta: null,
    live: null,
    liveRaw: null,
    conflictWindow: core.defaultWindow(),
    plans: [],
    custom: [],
    sources: [],
    statuses: [],
    targetYears: [],
    roadmap: null,
    roadmapTrack: "",
    sync: null,
    snapshotAt: null,
    poster: { contest: "" }
  };

  var SOON_WINDOW_S = 86400;
  var FILTER_IDS = ["filter-category", "filter-grade", "filter-recognition", "filter-verdict",
    "filter-difficulty", "filter-effort", "filter-search"];

  var SNAPSHOT_URL = "./data/snapshot.json";
  var STORE_PLANS = "contest-radar-plans";
  var STORE_CUSTOM = "contest-radar-custom";
  var STORE_WINDOW = "contest-radar-conflict-window";
  var POSTER_WIDTH = 1080;
  var POSTER_HEIGHT = 1350;
  var POSTER_PAPER = "#F5F3EF";
  var POSTER_CARD = "#FFFFFF";
  var POSTER_INK = "#171B21";
  var POSTER_MUTED = "#4E5663";
  var POSTER_CLAY = "#C2412D";
  var POSTER_SLATE = "#2B4C7E";
  var POSTER_GRID = "#E6E1D7";
  var POSTER_GOLD = "#F2C879";
  var POSTER_FONT = '"PingFang SC", "Microsoft YaHei", "Segoe UI", sans-serif';

  var FEEDBACK_ISSUES_URL = "https://github.com/2687386380-afk/contest-radar/issues";
  var FEEDBACK_MAILTO = "mailto:2687386380@qq.com";
  var FEEDBACK_EMAIL = "2687386380@qq.com";
  var AUTHOR_HOME_URL = "https://zhuoyixie.com";

  var toastTimer = null;
  var roadmapResizeTimer = null;
  var svgKit = null;

  function $(id) {
    return document.getElementById(id);
  }

  function clear(node) {
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function appendAll(node, children) {
    if (children === null || children === undefined || children === false) {
      return;
    }
    if (Array.isArray(children)) {
      children.forEach(function (child) {
        appendAll(node, child);
      });
      return;
    }
    if (children instanceof Node) {
      node.appendChild(children);
      return;
    }
    node.appendChild(document.createTextNode(String(children)));
  }

  function el(tag, props, children) {
    var node = document.createElement(tag);
    var pendingValue = null;
    if (props) {
      Object.keys(props).forEach(function (key) {
        var value = props[key];
        if (value === null || value === undefined || value === false) {
          return;
        }
        if (key === "class") {
          node.className = String(value);
        } else if (key === "text") {
          node.textContent = String(value);
        } else if (key === "value") {
          pendingValue = String(value);
        } else if (key === "dataset") {
          Object.keys(value).forEach(function (dataKey) {
            node.dataset[dataKey] = String(value[dataKey]);
          });
        } else if (key.slice(0, 2) === "on" && typeof value === "function") {
          node.addEventListener(key.slice(2).toLowerCase(), value);
        } else {
          node.setAttribute(key, value === true ? "" : String(value));
        }
      });
    }
    appendAll(node, children);
    if (pendingValue !== null) {
      node.value = pendingValue;
    }
    return node;
  }

  function safeUrl(url) {
    if (typeof url !== "string") {
      return "#";
    }
    var trimmed = url.trim();
    if (/^https?:\/\//i.test(trimmed)) {
      return trimmed;
    }
    return "#";
  }

  function externalLink(label, url) {
    return el("a", {
      class: "link-chip",
      href: safeUrl(url),
      target: "_blank",
      rel: "noopener noreferrer",
      text: label
    });
  }

  function toast(message, kind) {
    var node = $("toast");
    if (!node) {
      return;
    }
    node.textContent = message;
    node.className = "toast is-visible" + (kind ? " toast-" + kind : "");
    if (toastTimer) {
      clearTimeout(toastTimer);
    }
    toastTimer = setTimeout(function () {
      node.className = "toast";
    }, 2800);
  }

  function api(method, url, body) {
    var options = { method: method, headers: { Accept: "application/json" } };
    if (body !== undefined) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }
    return fetch(url, options).then(function (response) {
      return response.text().then(function (raw) {
        var data = null;
        try {
          data = raw ? JSON.parse(raw) : null;
        } catch (err) {
          data = null;
        }
        if (!response.ok) {
          throw new Error((data && data.error) || ("请求失败：" + response.status));
        }
        return data;
      });
    });
  }

  function readStore(key) {
    try {
      var raw = window.localStorage.getItem(key);
      var data = raw ? JSON.parse(raw) : [];
      return Array.isArray(data) ? data : [];
    } catch (err) {
      return [];
    }
  }

  function writeStore(key, list) {
    try {
      window.localStorage.setItem(key, JSON.stringify(list));
      return true;
    } catch (err) {
      return false;
    }
  }

  function nextId(list) {
    return list.reduce(function (max, item) {
      return Math.max(max, Number(item.id) || 0);
    }, 0) + 1;
  }

  function nowText() {
    var moment = new Date();
    return moment.getFullYear() + "-" + pad(moment.getMonth() + 1) + "-" + pad(moment.getDate()) +
      " " + pad(moment.getHours()) + ":" + pad(moment.getMinutes()) + ":" + pad(moment.getSeconds());
  }

  function isStatic() {
    return state.mode === "static";
  }

  function downloadBlob(blob, filename) {
    var url = URL.createObjectURL(blob);
    var link = el("a", { href: url, download: filename, class: "hidden-link" });
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.setTimeout(function () {
      URL.revokeObjectURL(url);
    }, 1000);
  }

  function formatCountdown(delta) {
    if (delta === null || delta === undefined || isNaN(delta)) {
      return "未知";
    }
    var value = Math.floor(delta);
    if (value < 0) {
      return "已开赛";
    }
    var days = Math.floor(value / 86400);
    var hours = Math.floor((value % 86400) / 3600);
    var minutes = Math.floor((value % 3600) / 60);
    var seconds = value % 60;
    if (days > 0) {
      return days + " 天 " + pad(hours) + " 小时 " + pad(minutes) + " 分";
    }
    if (hours > 0) {
      return hours + " 小时 " + pad(minutes) + " 分 " + pad(seconds) + " 秒";
    }
    return pad(minutes) + " 分 " + pad(seconds) + " 秒";
  }

  function pad(value) {
    return value < 10 ? "0" + value : String(value);
  }

  function formatSpan(seconds) {
    var value = Math.max(0, Math.floor(seconds));
    var hours = Math.floor(value / 3600);
    var minutes = Math.floor((value % 3600) / 60);
    if (hours > 0) {
      return hours + " 小时 " + pad(minutes) + " 分";
    }
    return pad(minutes) + " 分 " + pad(value % 60) + " 秒";
  }

  function isSoon(startTs) {
    var delta = startTs - Math.floor(Date.now() / 1000);
    return delta >= 0 && delta <= SOON_WINDOW_S;
  }

  function categoryName(key) {
    if (!state.meta || !key) {
      return key || "未分类";
    }
    var found = state.meta.categories.filter(function (item) {
      return item.key === key;
    });
    return found.length ? found[0].name : key;
  }

  function emptyState(text) {
    return el("div", { class: "empty", text: text });
  }

  // ---------- 主题与标签页 ----------

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    var button = $("theme-toggle");
    button.textContent = theme === "sun" ? "切换 Night Ops" : "切换 Tactical Paper";
    try {
      window.localStorage.setItem("contest-radar-theme", theme);
    } catch (err) {
      /* 隐私模式下忽略 */
    }
  }

  function initTheme() {
    var stored = null;
    try {
      stored = window.localStorage.getItem("contest-radar-theme");
    } catch (err) {
      stored = null;
    }
    applyTheme(stored === "night" ? "night" : "sun");
    $("theme-toggle").addEventListener("click", function () {
      var current = document.documentElement.getAttribute("data-theme");
      applyTheme(current === "sun" ? "night" : "sun");
    });
  }

  function activateTab(name) {
    var buttons = document.querySelectorAll(".tab-btn");
    Array.prototype.forEach.call(buttons, function (button) {
      button.classList.toggle("is-active", button.dataset.tab === name);
    });
    ["roadmap", "live", "matrix", "plan", "custom"].forEach(function (panel) {
      $("panel-" + panel).classList.toggle("is-active", panel === name);
    });
    if (name === "roadmap") {
      renderRoadmap();
    }
  }

  function initTabs() {
    var buttons = document.querySelectorAll(".tab-btn");
    Array.prototype.forEach.call(buttons, function (button) {
      button.addEventListener("click", function () {
        activateTab(button.dataset.tab);
      });
    });
  }

  // ---------- 快捷键与弹窗 ----------

  function isEditable(node) {
    if (!node) {
      return false;
    }
    var tag = node.tagName;
    return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || node.isContentEditable;
  }

  function openShortcuts() {
    $("shortcuts-modal").hidden = false;
    $("btn-close-shortcuts").focus();
  }

  function closeShortcuts() {
    var modal = $("shortcuts-modal");
    if (modal.hidden) {
      return false;
    }
    modal.hidden = true;
    return true;
  }

  function clearFilters() {
    var had = FILTER_IDS.some(function (id) {
      return $(id).value !== "";
    });
    FILTER_IDS.forEach(function (id) {
      $(id).value = "";
    });
    if (had) {
      renderMatrix();
      toast("已清空筛选条件");
    }
    return had;
  }

  function initShortcuts() {
    $("btn-shortcuts").addEventListener("click", openShortcuts);
    $("btn-close-shortcuts").addEventListener("click", closeShortcuts);
    $("shortcuts-backdrop").addEventListener("click", closeShortcuts);
    document.addEventListener("keydown", function (event) {
      if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) {
        return;
      }
      if (event.key === "Escape") {
        if (!closeHelp() && !closeShortcuts() && !closePoster()) {
          clearFilters();
        }
        return;
      }
      if (event.key === "?" && !isEditable(event.target)) {
        event.preventDefault();
        if (!$("help-modal").hidden) {
          return;
        }
        if ($("shortcuts-modal").hidden) {
          openShortcuts();
        } else {
          closeShortcuts();
        }
        return;
      }
      if (isEditable(event.target) || !$("shortcuts-modal").hidden || !$("help-modal").hidden) {
        return;
      }
      if (event.key === "/") {
        event.preventDefault();
        activateTab("matrix");
        var search = $("filter-search");
        search.focus();
        search.select();
      }
    });
  }

  // ---------- 说明与反馈弹窗 ----------

  function legacyCopy(text) {
    var area = el("textarea", { class: "hidden-link", readonly: true, value: text });
    document.body.appendChild(area);
    area.select();
    var copied = false;
    try {
      copied = document.execCommand("copy");
    } catch (err) {
      copied = false;
    }
    document.body.removeChild(area);
    return copied;
  }

  function copyText(text) {
    var clipboard = window.navigator && window.navigator.clipboard;
    if (clipboard && clipboard.writeText) {
      return clipboard.writeText(text).then(function () {
        return true;
      }, function () {
        return legacyCopy(text);
      });
    }
    return Promise.resolve(legacyCopy(text));
  }

  function copyEmail() {
    copyText(FEEDBACK_EMAIL).then(function (copied) {
      if (copied) {
        toast("邮箱已复制：" + FEEDBACK_EMAIL);
      } else {
        toast("复制失败，请手动复制：" + FEEDBACK_EMAIL, "warn");
      }
    });
  }

  function helpSection(title, children) {
    return el("section", { class: "help-section" }, [el("h3", { text: title })].concat(children));
  }

  function renderHelpBody() {
    var body = $("help-body");
    clear(body);
    body.appendChild(helpSection("30 秒上手", [
      el("ol", { class: "help-steps" }, [
        el("li", { text: "查看实时 Codeforces 赛程，自动标注周六 10:00–18:00 课程冲突预警。" }),
        el("li", { text: "浏览 23 项权威竞赛图谱与大学四年三轨路线图。" }),
        el("li", { text: "一键生成 1080×1350 杂志风「找队友海报」PNG；公网版每 6 小时自动更新。" }),
        el("li", { text: "每场即将开始的赛程都能一键导出 .ics 日历文件；不可用时段可以改成你自己的课程时间。" })
      ])
    ]));
    body.appendChild(helpSection("开源与定位", [
      el("p", {
        class: "help-text",
        text: "需求定义与验收由 Zhuoyi Xie 主导，多 Agent 协作构建；竞赛官网与赛程全量实测核验，绝不编造未公布的 DDL。"
      })
    ]));
    body.appendChild(helpSection("反馈与探讨", [
      el("div", { class: "help-contact" }, [
        el("span", { class: "help-contact-label", text: "GitHub Issues" }),
        externalLink("提交 Issue", FEEDBACK_ISSUES_URL)
      ]),
      el("div", { class: "help-contact" }, [
        el("span", { class: "help-contact-label", text: "邮箱交流" }),
        el("a", { class: "link-chip", href: FEEDBACK_MAILTO, text: FEEDBACK_EMAIL }),
        el("button", {
          class: "btn btn-ghost",
          type: "button",
          text: "复制邮箱",
          onclick: copyEmail
        })
      ]),
      el("div", { class: "help-contact" }, [
        el("span", { class: "help-contact-label", text: "作者主页" }),
        externalLink("zhuoyixie.com", AUTHOR_HOME_URL)
      ])
    ]));
  }

  function openHelp() {
    $("help-modal").hidden = false;
    $("btn-close-help").focus();
  }

  function closeHelp() {
    var modal = $("help-modal");
    if (modal.hidden) {
      return false;
    }
    modal.hidden = true;
    return true;
  }

  function initHelp() {
    renderHelpBody();
    $("btn-help").addEventListener("click", openHelp);
    $("btn-close-help").addEventListener("click", closeHelp);
    $("help-backdrop").addEventListener("click", closeHelp);
  }

  // ---------- 高含金量矩阵 ----------

  function fillSelect(select, options, formatter) {
    options.forEach(function (option) {
      var label = formatter ? formatter(option) : option;
      var value = typeof option === "string" ? option : option.key;
      select.appendChild(el("option", { value: value, text: label }));
    });
  }

  function initFilters() {
    fillSelect($("filter-category"), state.meta.categories, function (item) {
      return item.name;
    });
    fillSelect($("filter-grade"), state.meta.grades);
    fillSelect($("filter-recognition"), state.meta.recognition);
    fillSelect($("filter-verdict"), state.meta.verdicts);
    [1, 2, 3, 4, 5].forEach(function (level) {
      $("filter-difficulty").appendChild(el("option", { value: String(level), text: "≤ " + level }));
      $("filter-effort").appendChild(el("option", { value: String(level), text: "≤ " + level }));
    });
    fillSelect($("custom-category"), state.meta.categories, function (item) {
      return item.name;
    });

    ["filter-category", "filter-grade", "filter-recognition", "filter-verdict",
     "filter-difficulty", "filter-effort"].forEach(function (id) {
      $(id).addEventListener("change", renderMatrix);
    });
    $("filter-search").addEventListener("input", renderMatrix);
    $("btn-reset-filters").addEventListener("click", clearFilters);
  }

  function filterEntries() {
    var category = $("filter-category").value;
    var grade = $("filter-grade").value;
    var recognition = $("filter-recognition").value;
    var verdict = $("filter-verdict").value;
    var difficulty = $("filter-difficulty").value;
    var effort = $("filter-effort").value;
    var keyword = $("filter-search").value.trim().toLowerCase();

    return state.catalog.filter(function (entry) {
      if (category && entry.category !== category) {
        return false;
      }
      if (grade && entry.grades.indexOf(grade) === -1) {
        return false;
      }
      if (recognition && entry.recognition.indexOf(recognition) === -1) {
        return false;
      }
      if (verdict && entry.verdict !== verdict) {
        return false;
      }
      if (difficulty && entry.difficulty > parseInt(difficulty, 10)) {
        return false;
      }
      if (effort && entry.effort > parseInt(effort, 10)) {
        return false;
      }
      if (keyword) {
        var haystack = [entry.name, entry.short_name, entry.summary, entry.cycle]
          .concat(entry.directions || [])
          .join(" ")
          .toLowerCase();
        if (haystack.indexOf(keyword) === -1) {
          return false;
        }
      }
      return true;
    });
  }

  function meter(label, value) {
    return el("span", { class: "meter" }, [
      el("span", { class: "meter-label", text: label }),
      el("span", { class: "meter-dots" }, [1, 2, 3, 4, 5].map(function (level) {
        return el("span", { class: level <= value ? "dot is-on" : "dot" });
      }))
    ]);
  }

  function verdictClass(verdict) {
    if (verdict === "强烈建议") {
      return "badge badge-strong";
    }
    if (verdict === "限时参与") {
      return "badge badge-limited";
    }
    return "badge badge-warmup";
  }

  function matrixCard(entry) {
    var links = [externalLink("官网", entry.official_url)];
    if (entry.notice_url && entry.notice_url !== entry.official_url) {
      links.push(externalLink("官方通知", entry.notice_url));
    }
    (entry.links || []).forEach(function (link) {
      if (link.url !== entry.official_url) {
        links.push(externalLink(link.label, link.url));
      }
    });

    return el("article", { class: "card" }, [
      el("header", { class: "card-head" }, [
        el("h3", { class: "card-title", text: entry.name }),
        el("span", { class: verdictClass(entry.verdict), text: entry.verdict })
      ]),
      el("div", { class: "chip-row" }, [
        el("span", { class: "chip chip-category", text: categoryName(entry.category) }),
        el("span", { class: "chip", text: entry.short_name })
      ].concat(entry.grades.map(function (grade) {
        return el("span", { class: "chip chip-grade", text: grade });
      }))),
      el("p", { class: "card-line", text: entry.cycle }),
      el("p", { class: "card-summary", text: entry.summary }),
      el("div", { class: "chip-row" }, entry.recognition.map(function (item) {
        return el("span", { class: "chip chip-recognition", text: item });
      })),
      el("div", { class: "meter-row" }, [
        meter("难度", entry.difficulty),
        meter("投入", entry.effort)
      ]),
      el("div", { class: "card-actions" }, links.concat([
        posterButton(entry.name),
        el("button", {
          class: "btn btn-primary",
          type: "button",
          text: "加入规划",
          onclick: function () {
            addPlan({
              contest_key: entry.id,
              title: entry.name,
              category: entry.category,
              official_url: entry.official_url
            });
          }
        })
      ]))
    ]);
  }

  function renderMatrix() {
    var list = $("matrix-list");
    clear(list);
    var entries = filterEntries();
    $("matrix-count").textContent = entries.length + " 项";
    if (!entries.length) {
      list.appendChild(emptyState("没有符合筛选条件的赛事，试试放宽筛选或清空关键词。"));
      return;
    }
    entries.forEach(function (entry) {
      list.appendChild(matrixCard(entry));
    });
  }

  // ---------- 实时赛程 ----------

  function liveCard(item, showCountdown) {
    var head = [
      el("h3", { class: "card-title" }, [
        el("a", {
          class: "card-link",
          href: safeUrl(item.url),
          target: "_blank",
          rel: "noopener noreferrer",
          text: item.title
        })
      ]),
      el("span", { class: "badge badge-source", text: item.source_name })
    ];

    var chips = [
      el("span", { class: "chip chip-time", text: item.start_weekday + " " + item.start_local }),
      el("span", { class: "chip", text: "时长 " + item.duration_text })
    ];

    if (showCountdown) {
      chips.push(el("span", {
        class: "badge badge-soon",
        dataset: { soonTs: String(item.start_ts) },
        hidden: !isSoon(item.start_ts),
        text: "🔥 24h 内开赛"
      }));
    }

    var body = [el("div", { class: "chip-row" }, chips)];

    if (showCountdown) {
      body.push(el("p", { class: "countdown" }, [
        el("span", { class: "countdown-label", text: "距开赛 " }),
        el("span", {
          class: "countdown-value",
          dataset: { startTs: item.start_ts },
          text: item.countdown_text
        })
      ]));
    } else {
      body.push(el("p", { class: "card-line", text: "已结束 · 结束于 " + item.end_local }));
    }

    if (item.conflict) {
      body.push(el("p", { class: "conflict" }, [
        el("span", { class: "conflict-tag", text: "冲突预警" }),
        el("span", { text: " 与 " + item.conflict_window + " 个人不可用时段重叠" })
      ]));
    }

    var actions = [
      externalLink("官方赛页", item.url)
    ];

    if (showCountdown && core.canExportIcs(item)) {
      actions.push(el("button", {
        class: "btn btn-ics",
        type: "button",
        text: "加入日历 (.ics)",
        onclick: function () {
          downloadIcs(item);
        }
      }));
    }

    actions.push(el("button", {
      class: "btn btn-ghost",
      type: "button",
      text: "加入规划",
      onclick: function () {
        addPlan({
          contest_key: item.key,
          title: item.title,
          category: "algo",
          official_url: item.url
        });
      }
    }));

    body.push(el("div", { class: "card-actions" }, actions));

    return el("article", { class: item.conflict ? "card card-conflict" : "card" },
      [el("header", { class: "card-head" }, head)].concat(body));
  }

  function feedCard(item) {
    return el("article", { class: "card card-muted" }, [
      el("header", { class: "card-head" }, [
        el("h3", { class: "card-title" }, [
          el("a", {
            class: "card-link",
            href: safeUrl(item.url),
            target: "_blank",
            rel: "noopener noreferrer",
            text: item.title
          })
        ]),
        el("span", { class: "badge badge-source", text: item.source_name })
      ]),
      el("p", { class: "card-line", text: item.published_local ? ("发布时间 " + item.published_local) : "来源未提供时间" }),
      el("div", { class: "card-actions" }, [
        externalLink("查看来源", item.url),
        el("button", {
          class: "btn btn-ghost",
          type: "button",
          text: "加入规划",
          onclick: function () {
            addPlan({
              contest_key: item.key,
              title: item.title,
              category: "",
              official_url: item.url
            });
          }
        })
      ])
    ]);
  }

  function renderSourcesReport(report) {
    var box = $("live-sources");
    clear(box);
    report.sources.forEach(function (source) {
      var chip = el("span", { class: source.ok ? "chip chip-ok" : "chip chip-fail" }, [
        el("span", { text: source.name }),
        el("span", { text: source.ok ? " 正常" : " 失败" })
      ]);
      if (!source.ok && source.error) {
        chip.appendChild(el("span", { class: "chip-error", text: " · " + source.error }));
      }
      box.appendChild(chip);
    });
  }

  function renderLive(payload) {
    state.liveRaw = payload;
    drawLive(core.applyConflictWindow(payload, state.conflictWindow));
    if (payload.errors && payload.errors.length) {
      toast("部分数据源失败：" + payload.errors.join("；"), "warn");
    }
  }

  function redrawLive() {
    if (state.liveRaw) {
      drawLive(core.applyConflictWindow(state.liveRaw, state.conflictWindow));
    }
  }

  function drawLive(view) {
    state.live = view;
    var updated = new Date(view.generated_at * 1000);
    $("live-status").textContent =
      "最近同步 " + updated.toLocaleString("zh-CN") +
      (view.snapshot ? "（静态快照）" : view.cached ? "（缓存）" : "（实时）");
    renderSourcesReport(view);

    var upcomingBox = $("live-upcoming");
    clear(upcomingBox);
    $("live-upcoming-count").textContent = String(view.upcoming.length);
    if (!view.upcoming.length) {
      upcomingBox.appendChild(emptyState("暂无即将开始的比赛。"));
    }
    view.upcoming.forEach(function (item) {
      upcomingBox.appendChild(liveCard(item, true));
    });

    var recentBox = $("live-recent");
    clear(recentBox);
    $("live-recent-count").textContent = String(view.recent.length);
    if (!view.recent.length) {
      recentBox.appendChild(emptyState("暂无近期已结束的比赛。"));
    }
    view.recent.forEach(function (item) {
      recentBox.appendChild(liveCard(item, false));
    });

    var undatedBox = $("live-undated");
    clear(undatedBox);
    $("live-undated-count").textContent = String(view.undated.length);
    if (!view.undated.length) {
      undatedBox.appendChild(emptyState("当前没有待确认条目。"));
    }
    view.undated.forEach(function (item) {
      undatedBox.appendChild(feedCard(item));
    });
  }

  // ---------- 个人不可用时段 ----------

  function loadConflictWindow() {
    var stored = null;
    try {
      stored = JSON.parse(window.localStorage.getItem(STORE_WINDOW));
    } catch (err) {
      stored = null;
    }
    var parsed = core.normalizeWindow(stored);
    state.conflictWindow = parsed || core.defaultWindow();
  }

  function saveConflictWindow(slot) {
    try {
      window.localStorage.setItem(STORE_WINDOW, JSON.stringify(slot));
      return true;
    } catch (err) {
      return false;
    }
  }

  function syncWindowForm() {
    var slot = state.conflictWindow;
    core.WEEKDAYS.forEach(function (name, index) {
      var box = $("conflict-day-" + index);
      box.checked = slot.days.indexOf(index) !== -1;
    });
    $("conflict-start").value = String(slot.start);
    $("conflict-end").value = String(slot.end);
    $("conflict-summary").textContent = core.windowLabel(slot);
  }

  function readWindowForm() {
    var days = [];
    core.WEEKDAYS.forEach(function (name, index) {
      if ($("conflict-day-" + index).checked) {
        days.push(index);
      }
    });
    return core.normalizeWindow({
      days: days,
      start: parseInt($("conflict-start").value, 10),
      end: parseInt($("conflict-end").value, 10)
    });
  }

  function applyWindowForm() {
    var next = readWindowForm();
    if (!next) {
      toast("至少勾选一天，且开始小时必须早于结束小时", "warn");
      syncWindowForm();
      return;
    }
    state.conflictWindow = next;
    saveConflictWindow(next);
    syncWindowForm();
    redrawLive();
    toast("冲突预警已按 " + core.windowLabel(next) + " 重算");
  }

  function initConflictSettings() {
    loadConflictWindow();
    var startSelect = $("conflict-start");
    var endSelect = $("conflict-end");
    for (var hour = 0; hour <= 23; hour += 1) {
      startSelect.appendChild(el("option", {
        value: String(hour),
        text: (hour < 10 ? "0" + hour : hour) + ":00"
      }));
    }
    for (var endHour = 1; endHour <= 24; endHour += 1) {
      endSelect.appendChild(el("option", {
        value: String(endHour),
        text: (endHour < 10 ? "0" + endHour : endHour) + ":00"
      }));
    }
    syncWindowForm();

    core.WEEKDAYS.forEach(function (name, index) {
      $("conflict-day-" + index).addEventListener("change", applyWindowForm);
    });
    startSelect.addEventListener("change", applyWindowForm);
    endSelect.addEventListener("change", applyWindowForm);
    $("btn-conflict-reset").addEventListener("click", function () {
      state.conflictWindow = core.defaultWindow();
      saveConflictWindow(state.conflictWindow);
      syncWindowForm();
      redrawLive();
      toast("已恢复默认时段：" + core.windowLabel(state.conflictWindow));
    });
  }

  // ---------- 单场赛程导出 .ics ----------

  function downloadIcs(item) {
    var text = core.buildIcs(item, Math.floor(Date.now() / 1000));
    if (!text) {
      toast("该赛程没有明确的起止时间，不能导出日历", "warn");
      return;
    }
    downloadBlob(new Blob([text], { type: "text/calendar;charset=utf-8" }),
      core.icsFileName(item));
    toast("已导出 .ics，双击即可导入系统日历");
  }

  function fetchSnapshot() {
    return fetch(SNAPSHOT_URL, { headers: { Accept: "application/json" } })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("快照不存在（HTTP " + response.status + "）");
        }
        return response.json();
      });
  }

  function applySnapshotLive(snapshot) {
    state.snapshotAt = snapshot.generated_at;
    renderLive(Object.assign({}, snapshot.live, { cached: false, snapshot: true }));
  }

  function loadLive(refresh) {
    if (isStatic()) {
      return fetchSnapshot()
        .then(function (snapshot) {
          applySnapshotLive(snapshot);
          if (refresh) {
            toast("已重新读取静态快照");
          }
        })
        .catch(function (err) {
          $("live-status").textContent = "读取快照失败：" + err.message;
          toast("读取快照失败：" + err.message, "warn");
        });
    }
    var status = $("live-status");
    status.textContent = "正在同步公开数据源…";
    $("btn-refresh-live").disabled = true;
    return api("GET", "/api/live" + (refresh ? "?refresh=1" : ""))
      .then(renderLive)
      .catch(function (err) {
        status.textContent = "同步失败：" + err.message;
        toast("同步失败：" + err.message, "warn");
      })
      .then(function () {
        $("btn-refresh-live").disabled = false;
        return loadSyncMeta();
      });
  }

  function tickCountdowns() {
    var now = Math.floor(Date.now() / 1000);
    var nodes = document.querySelectorAll("[data-start-ts]");
    Array.prototype.forEach.call(nodes, function (node) {
      var start = parseInt(node.dataset.startTs, 10);
      if (isNaN(start)) {
        return;
      }
      node.textContent = formatCountdown(start - now);
    });
    var soonNodes = document.querySelectorAll("[data-soon-ts]");
    Array.prototype.forEach.call(soonNodes, function (node) {
      var start = parseInt(node.dataset.soonTs, 10);
      if (isNaN(start)) {
        return;
      }
      var delta = start - now;
      node.hidden = delta < 0 || delta > SOON_WINDOW_S;
    });
    renderSyncBox();
  }

  // ---------- 同步状态 ----------

  function renderSyncBox() {
    var meta = state.sync;
    var last = $("sync-last");
    var next = $("sync-next");
    if (isStatic()) {
      last.textContent = "静态快照：" +
        (state.snapshotAt ? new Date(state.snapshotAt * 1000).toLocaleString("zh-CN") : "尚未读取");
      next.textContent = "数据由定时任务每 6 小时自动更新";
      return;
    }
    if (!meta) {
      last.textContent = "上次同步：—";
      next.textContent = "下次自动同步：—";
      return;
    }
    last.textContent = "上次同步：" +
      (meta.last_sync_ts ? new Date(meta.last_sync_ts * 1000).toLocaleString("zh-CN") : "尚未同步");
    if (!meta.auto_enabled || !meta.next_sync_ts) {
      next.textContent = "下次自动同步：已关闭";
      return;
    }
    var remain = meta.next_sync_ts - Date.now() / 1000;
    next.textContent = "下次自动同步：" +
      (remain > 0 ? formatSpan(remain) + " 后" : "即将开始");
  }

  function loadSyncMeta() {
    if (isStatic()) {
      renderSyncBox();
      return Promise.resolve();
    }
    return api("GET", "/api/sync")
      .then(function (data) {
        state.sync = data;
        renderSyncBox();
      })
      .catch(function () {
        /* 同步状态只是辅助信息，拉取失败不影响主流程 */
      });
  }

  // ---------- 规划看板 ----------

  function normalizePlan(payload) {
    var url = typeof payload.official_url === "string" ? payload.official_url.trim() : "";
    var year = null;
    if (payload.target_year !== null && payload.target_year !== undefined && payload.target_year !== "") {
      var parsed = Number(payload.target_year);
      year = isNaN(parsed) ? null : parsed;
    }
    return {
      contest_key: String(payload.contest_key || "").trim(),
      title: String(payload.title || "").trim(),
      category: String(payload.category || "").trim(),
      status: state.statuses.indexOf(payload.status) !== -1 ? payload.status : (state.statuses[0] || "观望"),
      target_year: year,
      teammates: String(payload.teammates || "").trim(),
      notes: String(payload.notes || "").trim(),
      deadline: String(payload.deadline || "").trim(),
      official_url: /^https?:\/\//i.test(url) ? url : ""
    };
  }

  function addPlan(payload) {
    var exists = state.plans.some(function (plan) {
      return plan.contest_key === payload.contest_key;
    });
    if (exists) {
      toast("该赛事已在规划看板中", "warn");
      return;
    }
    if (isStatic()) {
      var list = readStore(STORE_PLANS);
      var record = normalizePlan(payload);
      if (!record.contest_key || !record.title) {
        toast("加入失败：赛事信息不完整", "warn");
        return;
      }
      record.id = nextId(list);
      record.created_at = nowText();
      record.updated_at = record.created_at;
      list.unshift(record);
      if (!writeStore(STORE_PLANS, list)) {
        toast("加入失败：浏览器本地存储不可用", "warn");
        return;
      }
      toast("已加入规划看板（保存在本机浏览器）");
      loadPlans();
      return;
    }
    api("POST", "/api/plans", payload)
      .then(function () {
        toast("已加入规划看板");
        return loadPlans();
      })
      .catch(function (err) {
        toast("加入失败：" + err.message, "warn");
      });
  }

  function patchPlan(planId, field, value) {
    if (isStatic()) {
      var list = readStore(STORE_PLANS);
      var index = list.findIndex(function (plan) {
        return plan.id === planId;
      });
      if (index === -1) {
        toast("保存失败：规划不存在", "warn");
        loadPlans();
        return;
      }
      var record = list[index];
      if (field === "status") {
        if (state.statuses.indexOf(value) !== -1) {
          record.status = value;
        }
      } else if (field === "target_year") {
        var parsed = value === "" ? null : Number(value);
        record.target_year = isNaN(parsed) ? null : parsed;
      } else {
        record[field] = String(value).trim();
      }
      record.updated_at = nowText();
      list[index] = record;
      writeStore(STORE_PLANS, list);
      state.plans = list;
      var badge = $("plan-badge-" + planId);
      if (badge) {
        badge.textContent = record.status;
      }
      toast("已保存（保存在本机浏览器）");
      return;
    }
    var payload = {};
    payload[field] = value;
    api("PATCH", "/api/plans/" + planId, payload)
      .then(function (data) {
        var index2 = state.plans.findIndex(function (plan) {
          return plan.id === planId;
        });
        if (index2 !== -1) {
          state.plans[index2] = data.plan;
        }
        var badgeNode = $("plan-badge-" + planId);
        if (badgeNode) {
          badgeNode.textContent = data.plan.status;
        }
        toast("已保存");
      })
      .catch(function (err) {
        toast("保存失败：" + err.message, "warn");
        loadPlans();
      });
  }

  function removePlan(planId) {
    if (isStatic()) {
      var list = readStore(STORE_PLANS).filter(function (plan) {
        return plan.id !== planId;
      });
      writeStore(STORE_PLANS, list);
      toast("已删除");
      loadPlans();
      return;
    }
    api("DELETE", "/api/plans/" + planId)
      .then(function () {
        toast("已删除");
        return loadPlans();
      })
      .catch(function (err) {
        toast("删除失败：" + err.message, "warn");
      });
  }

  function planCard(plan) {
    var statusSelect = el("select", {
      id: "plan-status-" + plan.id,
      onchange: function (event) {
        patchPlan(plan.id, "status", event.target.value);
      }
    }, state.statuses.map(function (status) {
      return el("option", { value: status, text: status });
    }));
    statusSelect.value = plan.status;

    var yearSelect = el("select", {
      id: "plan-year-" + plan.id,
      onchange: function (event) {
        patchPlan(plan.id, "target_year", event.target.value);
      }
    }, [el("option", { value: "", text: "未设定" })].concat(state.targetYears.map(function (year) {
      return el("option", { value: String(year), text: String(year) });
    })));
    yearSelect.value = plan.target_year ? String(plan.target_year) : "";

    function inputField(label, field, value, placeholder) {
      var input = el("input", {
        id: "plan-" + field + "-" + plan.id,
        type: "text",
        maxlength: field === "notes" ? "500" : "120",
        value: value || "",
        placeholder: placeholder
      });
      input.addEventListener("change", function (event) {
        patchPlan(plan.id, field, event.target.value);
      });
      return el("label", { class: "field" }, [el("span", { text: label }), input]);
    }

    return el("article", { class: "card card-plan" }, [
      el("header", { class: "card-head" }, [
        el("h3", { class: "card-title", text: plan.title }),
        el("span", { class: "badge badge-status", id: "plan-badge-" + plan.id, text: plan.status })
      ]),
      el("div", { class: "chip-row" }, [
        el("span", { class: "chip chip-category", text: categoryName(plan.category) }),
        el("span", { class: "chip", text: "更新于 " + plan.updated_at })
      ]),
      el("div", { class: "form-grid" }, [
        el("label", { class: "field" }, [el("span", { text: "状态" }), statusSelect]),
        el("label", { class: "field" }, [el("span", { text: "目标年份" }), yearSelect]),
        inputField("官方 DDL（手填真实日期）", "deadline", plan.deadline, "例如：2027-03-15 23:59"),
        inputField("队友", "teammates", plan.teammates, "例如：张三（算法）、李四（论文）"),
        inputField("备注", "notes", plan.notes, "备赛计划、赛制要点")
      ]),
      el("div", { class: "card-actions" }, [
        externalLink("官网", plan.official_url),
        posterButton(plan.title),
        el("button", {
          class: "btn btn-danger",
          type: "button",
          text: "删除",
          onclick: function () {
            removePlan(plan.id);
          }
        })
      ])
    ]);
  }

  function renderPlans() {
    var list = $("plan-list");
    clear(list);
    $("plan-count").textContent = state.plans.length + " 项";
    if (!state.plans.length) {
      list.appendChild(emptyState("规划看板还是空的。到「高含金量矩阵」或「实时算法赛程」里点「加入规划」。"));
      return;
    }
    state.plans.forEach(function (plan) {
      list.appendChild(planCard(plan));
    });
  }

  function loadPlans() {
    if (isStatic()) {
      state.plans = readStore(STORE_PLANS);
      renderPlans();
      var staticTrack = currentRoadmapTrack();
      if (staticTrack) {
        renderRoadmapNodes(staticTrack);
      }
      return Promise.resolve();
    }
    return api("GET", "/api/plans").then(function (data) {
      state.plans = data.plans;
      state.statuses = data.statuses;
      state.targetYears = data.target_years;
      renderPlans();
      var track = currentRoadmapTrack();
      if (track) {
        renderRoadmapNodes(track);
      }
    });
  }

  function mdCell(value) {
    var text = value === null || value === undefined ? "" : String(value);
    text = text.replace(/\\/g, "\\\\").replace(/\|/g, "\\|");
    text = text.replace(/\r\n/g, "\n").replace(/\r/g, "\n").replace(/\n/g, "<br>");
    text = text.trim();
    return text || "—";
  }

  function buildMarkdown(plans) {
    var names = {};
    ((state.meta && state.meta.categories) || []).forEach(function (item) {
      names[item.key] = item.name;
    });
    var lines = [
      "# 我的竞赛规划（Contest Radar 导出）",
      "",
      "| 赛事 | 类别 | 状态 | 目标年份 | 官方 DDL | 队友 | 备注 | 官网 |",
      "| --- | --- | --- | --- | --- | --- | --- | --- |"
    ];
    if (!plans.length) {
      lines.push("| — | — | — | — | — | — | — | — |");
    }
    plans.forEach(function (plan) {
      var category = names[plan.category] || plan.category || "";
      lines.push("| " + [
        plan.title, category, plan.status, plan.target_year, plan.deadline,
        plan.teammates, plan.notes, plan.official_url
      ].map(mdCell).join(" | ") + " |");
    });
    lines.push("");
    return lines.join("\n");
  }

  function exportMarkdown() {
    if (isStatic()) {
      var blob = new Blob([buildMarkdown(state.plans)], { type: "text/markdown;charset=utf-8" });
      downloadBlob(blob, "contest-plan.md");
      toast("已导出 Markdown 表格");
      return;
    }
    var link = el("a", {
      href: "/api/export/markdown",
      download: "contest-plan.md",
      class: "hidden-link"
    });
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    toast("已导出 Markdown 表格");
  }

  // ---------- 自定义赛事 ----------

  function renderCustom() {
    var list = $("custom-list");
    clear(list);
    $("custom-count").textContent = state.custom.length + " 项";
    if (!state.custom.length) {
      list.appendChild(emptyState("还没有自定义赛事。"));
      return;
    }
    state.custom.forEach(function (item) {
      list.appendChild(el("article", { class: "card" }, [
        el("header", { class: "card-head" }, [
          el("h3", { class: "card-title", text: item.title }),
          el("span", { class: "badge badge-source", text: categoryName(item.category) })
        ]),
        el("div", { class: "chip-row" }, [
          el("span", { class: "chip chip-time", text: item.deadline ? ("DDL " + item.deadline) : "未填 DDL" }),
          el("span", { class: "chip", text: "录入于 " + item.created_at })
        ]),
        item.cycle ? el("p", { class: "card-line", text: item.cycle }) : null,
        item.notes ? el("p", { class: "card-summary", text: item.notes }) : null,
        el("div", { class: "card-actions" }, [
          externalLink("官网", item.official_url),
          el("button", {
            class: "btn btn-primary",
            type: "button",
            text: "加入规划",
            onclick: function () {
              addPlan({
                contest_key: "custom:" + item.id,
                title: item.title,
                category: item.category,
                official_url: item.official_url,
                deadline: item.deadline
              });
            }
          }),
          el("button", {
            class: "btn btn-danger",
            type: "button",
            text: "删除",
            onclick: function () {
              removeCustom(item.id);
            }
          })
        ])
      ]));
    });
  }

  function normalizeCustom(payload) {
    var url = typeof payload.official_url === "string" ? payload.official_url.trim() : "";
    return {
      title: String(payload.title || "").trim(),
      category: String(payload.category || "").trim(),
      official_url: /^https?:\/\//i.test(url) ? url : "",
      deadline: String(payload.deadline || "").trim(),
      cycle: String(payload.cycle || "").trim(),
      notes: String(payload.notes || "").trim()
    };
  }

  function removeCustom(customId) {
    if (isStatic()) {
      var list = readStore(STORE_CUSTOM).filter(function (item) {
        return item.id !== customId;
      });
      writeStore(STORE_CUSTOM, list);
      toast("已删除");
      loadCustom();
      return;
    }
    api("DELETE", "/api/custom/" + customId)
      .then(function () {
        toast("已删除");
        return loadCustom();
      })
      .catch(function (err) {
        toast("删除失败：" + err.message, "warn");
      });
  }

  function loadCustom() {
    if (isStatic()) {
      state.custom = readStore(STORE_CUSTOM);
      renderCustom();
      return Promise.resolve();
    }
    return api("GET", "/api/custom").then(function (data) {
      state.custom = data.custom;
      renderCustom();
    });
  }

  function submitCustom(event) {
    event.preventDefault();
    var payload = {
      title: $("custom-title").value,
      category: $("custom-category").value,
      official_url: $("custom-url").value,
      deadline: $("custom-deadline").value,
      cycle: $("custom-cycle").value,
      notes: $("custom-notes").value
    };
    if (isStatic()) {
      var list = readStore(STORE_CUSTOM);
      var record = normalizeCustom(payload);
      if (!record.title) {
        toast("录入失败：赛事名称不能为空", "warn");
        return;
      }
      record.id = nextId(list);
      record.created_at = nowText();
      list.unshift(record);
      if (!writeStore(STORE_CUSTOM, list)) {
        toast("录入失败：浏览器本地存储不可用", "warn");
        return;
      }
      $("custom-form").reset();
      toast("已录入（保存在本机浏览器）");
      loadCustom();
      return;
    }
    api("POST", "/api/custom", payload)
      .then(function () {
        $("custom-form").reset();
        toast("已录入");
        return loadCustom();
      })
      .catch(function (err) {
        toast("录入失败：" + err.message, "warn");
      });
  }

  // ---------- 数据源管理 ----------

  function renderSources() {
    var list = $("source-list");
    clear(list);
    if (isStatic()) {
      list.appendChild(emptyState("纯静态托管模式不保存自定义数据源，赛程来自定时生成的快照。"));
      return;
    }
    state.sources.forEach(function (source) {
      list.appendChild(el("div", { class: "source-item" }, [
        el("div", { class: "source-meta" }, [
          el("strong", { text: source.name }),
          el("span", { class: "source-url", text: source.url }),
          el("span", { class: "chip", text: source.type })
        ]),
        source.builtin
          ? el("span", { class: "chip", text: "内置" })
          : el("button", {
            class: "btn btn-danger",
            type: "button",
            text: "移除",
            onclick: function () {
              api("DELETE", "/api/sources/" + source.id)
                .then(function () {
                  toast("已移除数据源");
                  return loadSources();
                })
                .catch(function (err) {
                  toast("移除失败：" + err.message, "warn");
                });
            }
          })
      ]));
    });
  }

  function loadSources() {
    if (isStatic()) {
      state.sources = [];
      renderSources();
      return Promise.resolve();
    }
    return api("GET", "/api/sources").then(function (data) {
      state.sources = data.sources;
      renderSources();
    });
  }

  function submitSource(event) {
    event.preventDefault();
    if (isStatic()) {
      toast("静态模式下无法添加数据源", "warn");
      return;
    }
    api("POST", "/api/sources", {
      name: $("source-name").value,
      type: "rss",
      url: $("source-url").value
    })
      .then(function () {
        $("source-form").reset();
        toast("已添加数据源，正在同步");
        return Promise.all([loadSources(), loadLive(true)]);
      })
      .catch(function (err) {
        toast("添加失败：" + err.message, "warn");
      });
  }

  // ---------- 四年路线图 ----------

  var ROLE_KEYS = { "核心": "core", "加分": "plus", "练手": "warm", "主线": "main" };

  function roleKey(role) {
    return ROLE_KEYS[role] || "warm";
  }

  function svgProto(tag) {
    if (!svgKit) {
      svgKit = $("svg-kit").content;
    }
    return svgKit.querySelector(tag);
  }

  function svgEl(tag, attrs, children) {
    var node = svgProto(tag).cloneNode(false);
    if (attrs) {
      Object.keys(attrs).forEach(function (key) {
        var value = attrs[key];
        if (value === null || value === undefined || value === false) {
          return;
        }
        if (key === "text") {
          node.textContent = String(value);
        } else if (key.slice(0, 2) === "on" && typeof value === "function") {
          node.addEventListener(key.slice(2).toLowerCase(), value);
        } else {
          node.setAttribute(key, String(value));
        }
      });
    }
    appendAll(node, children);
    return node;
  }

  function measureText(text, size) {
    var chars = String(text);
    var total = 0;
    for (var i = 0; i < chars.length; i += 1) {
      total += chars.charCodeAt(i) > 0x2E80 ? size : size * 0.56;
    }
    return total;
  }

  function wrapText(text, maxWidth, size) {
    var chars = String(text);
    var lines = [];
    var current = "";
    for (var i = 0; i < chars.length; i += 1) {
      var next = current + chars.charAt(i);
      if (current && measureText(next, size) > maxWidth) {
        lines.push(current);
        current = chars.charAt(i);
      } else {
        current = next;
      }
    }
    if (current) {
      lines.push(current);
    }
    return lines;
  }

  function monthIndex(month) {
    return state.roadmap.month_order.indexOf(month);
  }

  function currentRoadmapTrack() {
    if (!state.roadmap) {
      return null;
    }
    var found = null;
    state.roadmap.tracks.forEach(function (track) {
      if (track.key === state.roadmapTrack) {
        found = track;
      }
    });
    return found || state.roadmap.tracks[0];
  }

  function focusRoadmapNode(nodeId) {
    var card = $("roadmap-node-" + nodeId);
    if (!card) {
      return;
    }
    if (card.scrollIntoView) {
      card.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    card.classList.add("is-flash");
    window.setTimeout(function () {
      card.classList.remove("is-flash");
    }, 1600);
  }

  function drawYearBlock(year, x, y, width) {
    var group = svgEl("g", {});
    var pad = 12;
    var inner = width - pad * 2;
    var cell = inner / 12;
    var cursor = y;

    var focusLines = wrapText(year.focus, inner - 8, 13);
    var headHeight = 46 + focusLines.length * 19 + 10;
    group.appendChild(svgEl("rect", {
      x: x, y: cursor, width: width, height: headHeight, rx: 12, class: "rm-head"
    }));
    group.appendChild(svgEl("text", {
      x: x + pad, y: cursor + 30, class: "rm-head-label", text: year.label
    }));
    group.appendChild(svgEl("text", {
      x: x + width - pad, y: cursor + 30, "text-anchor": "end",
      class: "rm-head-span", text: year.span
    }));
    focusLines.forEach(function (line, index) {
      group.appendChild(svgEl("text", {
        x: x + pad, y: cursor + 54 + index * 19, class: "rm-head-focus", text: line
      }));
    });
    cursor += headHeight + 10;

    state.roadmap.month_order.forEach(function (month, index) {
      var left = x + pad + index * cell;
      group.appendChild(svgEl("rect", {
        x: left, y: cursor, width: cell - 2, height: 22, rx: 4, class: "rm-month"
      }));
      group.appendChild(svgEl("text", {
        x: left + (cell - 2) / 2, y: cursor + 15, "text-anchor": "middle",
        class: "rm-month-text", text: String(month)
      }));
    });
    cursor += 22;

    // 战术标尺：按月细刻度，每季度一根主刻度
    group.appendChild(svgEl("rect", {
      x: x + pad, y: cursor, width: inner, height: 1.5, class: "rm-ruler"
    }));
    state.roadmap.month_order.forEach(function (month, index) {
      var major = index % 3 === 0;
      group.appendChild(svgEl("rect", {
        x: x + pad + index * cell,
        y: cursor,
        width: 1.5,
        height: major ? 10 : 5,
        class: major ? "rm-tick rm-tick-major" : "rm-tick"
      }));
    });
    cursor += 16;

    var lanes = [];
    year.nodes.forEach(function (node) {
      var span = node.spans[0];
      var center = Math.round((monthIndex(span[0]) + monthIndex(span[1])) / 2);
      var lane = 0;
      while (lane < lanes.length && lanes[lane].indexOf(center) !== -1) {
        lane += 1;
      }
      if (!lanes[lane]) {
        lanes[lane] = [];
      }
      lanes[lane].push(center);
      group.appendChild(svgEl("circle", {
        cx: x + pad + center * cell + (cell - 2) / 2,
        cy: cursor + 12 + lane * 14,
        r: 6,
        class: "rm-dot rm-dot-" + roleKey(node.role),
        onclick: function () {
          focusRoadmapNode(node.id);
        }
      }, [svgEl("title", {
        text: node.short + " · " + node.role + " · " + node.window_text
      })]));
    });
    cursor += 12 + lanes.length * 14 + 10;

    function drawRows(items, cls, prefix) {
      items.forEach(function (item) {
        item.spans.forEach(function (span) {
          var start = monthIndex(span[0]);
          var end = monthIndex(span[1]);
          group.appendChild(svgEl("rect", {
            x: x + pad + start * cell,
            y: cursor,
            width: (end - start + 1) * cell - 2,
            height: 16,
            rx: 6,
            class: cls
          }));
        });
        var lines = wrapText(prefix + item.label + "：" + item.note, inner, 12);
        lines.forEach(function (line, index) {
          group.appendChild(svgEl("text", {
            x: x + pad, y: cursor + 32 + index * 16, class: "rm-row-text", text: line
          }));
        });
        cursor += 16 + 10 + lines.length * 16 + 6;
      });
    }

    drawRows(year.windows, "rm-window", "赛季 ");
    drawRows(year.pitfalls, "rm-pitfall", "避坑 ");

    return { group: group, height: cursor - y };
  }

  function drawRoadmapSvg(track) {
    var stage = $("roadmap-svg-wrap");
    clear(stage);
    var width = stage.clientWidth || 1100;
    var wide = width >= 900;
    var gap = 16;
    var columnWidth = wide ? (width - gap * 3) / 4 : width;
    var groups = [];
    var height = 0;
    var cursor = 0;

    track.years.forEach(function (year, index) {
      var block = drawYearBlock(year, wide ? index * (columnWidth + gap) : 0, wide ? 0 : cursor, columnWidth);
      groups.push(block.group);
      if (wide) {
        height = Math.max(height, block.height);
      } else {
        cursor += block.height + 20;
        height = cursor - 20;
      }
    });

    stage.appendChild(svgEl("svg", {
      width: width,
      height: height,
      viewBox: "0 0 " + width + " " + height,
      role: "img",
      "aria-label": track.name + " 四年时间轴"
    }, groups));
  }

  function renderRoadmapTracks() {
    var box = $("roadmap-tracks");
    clear(box);
    state.roadmap.tracks.forEach(function (track) {
      box.appendChild(el("button", {
        class: "track-btn" + (track.key === state.roadmapTrack ? " is-active" : ""),
        type: "button",
        dataset: { track: track.key },
        onclick: function () {
          state.roadmapTrack = track.key;
          renderRoadmap();
        }
      }, [
        el("span", { class: "track-name", text: track.name }),
        el("span", { class: "track-badge", text: track.badge })
      ]));
    });
  }

  function renderRoadmapPrinciple(track) {
    var box = $("roadmap-principle");
    clear(box);
    box.appendChild(el("strong", { text: "路线原则 · " + track.badge }));
    box.appendChild(el("p", { class: "principle-text", text: track.principle }));
    box.appendChild(el("p", { class: "card-line", text: track.goal }));
  }

  function renderRoadmapLegend() {
    var box = $("roadmap-legend");
    clear(box);
    var items = [
      { cls: "swatch swatch-window", text: "赛季窗口" },
      { cls: "swatch swatch-pitfall", text: "避坑提醒区" }
    ];
    state.roadmap.roles.forEach(function (role) {
      items.push({ cls: "swatch swatch-" + roleKey(role), text: role + "节点" });
    });
    items.forEach(function (item) {
      box.appendChild(el("span", { class: "legend-item" }, [
        el("span", { class: item.cls }),
        el("span", { text: item.text })
      ]));
    });
  }

  function roadmapNodeCard(year, node) {
    var inPlan = state.plans.some(function (plan) {
      return plan.contest_key === node.plan_payload.contest_key;
    });
    return el("article", { class: "card", id: "roadmap-node-" + node.id }, [
      el("header", { class: "card-head" }, [
        el("h3", { class: "card-title", text: node.title }),
        el("span", { class: "badge badge-role badge-" + roleKey(node.role), text: node.role })
      ]),
      el("div", { class: "chip-row" }, [
        el("span", { class: "chip chip-grade", text: year.label + " " + year.span }),
        el("span", { class: "chip chip-time", text: "窗口 " + node.window_text }),
        el("span", { class: "chip", text: "目标 " + node.target_year + " 年" }),
        node.category ? el("span", { class: "chip chip-category", text: categoryName(node.category) }) : null
      ]),
      el("p", { class: "card-summary", text: node.why }),
      node.caution ? el("p", { class: "conflict", text: "提醒：" + node.caution }) : null,
      node.cycle ? el("p", { class: "card-line", text: node.cycle }) : null,
      el("div", { class: "card-actions" }, [
        node.official_url ? externalLink("官网", node.official_url) : null,
        el("button", {
          class: inPlan ? "btn btn-ghost" : "btn btn-primary",
          type: "button",
          disabled: inPlan,
          text: inPlan ? "已在规划看板" : "一键加入我的参赛规划",
          onclick: function () {
            addPlan(node.plan_payload);
          }
        })
      ])
    ]);
  }

  function renderRoadmapNodes(track) {
    var box = $("roadmap-nodes");
    clear(box);
    var total = 0;
    track.years.forEach(function (year) {
      year.nodes.forEach(function (node) {
        box.appendChild(roadmapNodeCard(year, node));
        total += 1;
      });
    });
    $("roadmap-count").textContent = total + " 个节点";
  }

  function renderRoadmap() {
    var track = currentRoadmapTrack();
    if (!track) {
      return;
    }
    state.roadmapTrack = track.key;
    renderRoadmapTracks();
    renderRoadmapPrinciple(track);
    renderRoadmapLegend();
    drawRoadmapSvg(track);
    renderRoadmapNodes(track);
  }

  function loadRoadmap() {
    return api("GET", "/api/roadmap").then(function (data) {
      state.roadmap = data;
      state.roadmapTrack = data.tracks[0].key;
      renderRoadmap();
    });
  }

  // ---------- 找队友海报（canvas 实时渲染 1080×1350 PNG） ----------

  function posterButton(contestTitle) {
    return el("button", {
      class: "btn btn-poster",
      type: "button",
      text: "生成找队友卡",
      onclick: function () {
        openPoster(contestTitle);
      }
    });
  }

  function openPoster(contestTitle) {
    state.poster.contest = String(contestTitle || "");
    $("poster-contest").value = state.poster.contest;
    $("poster-modal").hidden = false;
    drawPoster();
    $("poster-gap").focus();
  }

  function closePoster() {
    var modal = $("poster-modal");
    if (modal.hidden) {
      return false;
    }
    modal.hidden = true;
    return true;
  }

  function posterCorners(ctx, x, y, width, height) {
    var length = 28;
    ctx.strokeStyle = POSTER_CLAY;
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(x, y + length);
    ctx.lineTo(x, y);
    ctx.lineTo(x + length, y);
    ctx.moveTo(x + width - length, y);
    ctx.lineTo(x + width, y);
    ctx.lineTo(x + width, y + length);
    ctx.moveTo(x + width, y + height - length);
    ctx.lineTo(x + width, y + height);
    ctx.lineTo(x + width - length, y + height);
    ctx.moveTo(x + length, y + height);
    ctx.lineTo(x, y + height);
    ctx.lineTo(x, y + height - length);
    ctx.stroke();
  }

  function wrapCanvasText(ctx, text, maxWidth) {
    var chars = String(text);
    var lines = [];
    var current = "";
    for (var i = 0; i < chars.length; i += 1) {
      var next = current + chars.charAt(i);
      if (current && ctx.measureText(next).width > maxWidth) {
        lines.push(current);
        current = chars.charAt(i);
      } else {
        current = next;
      }
    }
    if (current) {
      lines.push(current);
    }
    return lines;
  }

  function posterSection(ctx, y, label, text, fontSize, maxLines) {
    var lineHeight = Math.round(fontSize * 1.28);
    var bodyFont = "900 " + fontSize + "px " + POSTER_FONT;
    ctx.font = bodyFont;
    var lines = wrapCanvasText(ctx, text, 812);
    if (lines.length > maxLines) {
      lines = lines.slice(0, maxLines);
      lines[maxLines - 1] = lines[maxLines - 1] + "…";
    }
    var height = 64 + lines.length * lineHeight + 22;
    ctx.fillStyle = POSTER_CARD;
    ctx.fillRect(90, y, 900, height);
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = POSTER_INK;
    ctx.strokeRect(90, y, 900, height);
    ctx.fillStyle = POSTER_CLAY;
    ctx.fillRect(90, y, 6, height);
    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    ctx.fillStyle = POSTER_SLATE;
    ctx.font = "800 26px " + POSTER_FONT;
    ctx.fillText(label, 134, y + 44);
    ctx.fillStyle = POSTER_INK;
    ctx.font = bodyFont;
    lines.forEach(function (line, index) {
      ctx.fillText(line, 134, y + 64 + Math.round(fontSize * 0.9) + index * lineHeight);
    });
    return y + height + 20;
  }

  function drawPoster() {
    var canvas = $("poster-canvas");
    if (!canvas || !canvas.getContext) {
      return;
    }
    var ctx = canvas.getContext("2d");
    var contest = state.poster.contest || "未命名赛事";
    var gap = $("poster-gap").value.trim() || "找算法 / 前端 / 论文队友";
    var contact = $("poster-contact").value.trim() || "微信 / QQ（自行填写）";
    var note = $("poster-note").value.trim();
    var reach = note ? (contact + " · " + note) : contact;

    // 温润米灰纸 + 沙盘网格
    ctx.fillStyle = POSTER_PAPER;
    ctx.fillRect(0, 0, POSTER_WIDTH, POSTER_HEIGHT);
    ctx.strokeStyle = POSTER_GRID;
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (var gx = 0; gx <= POSTER_WIDTH; gx += 40) {
      ctx.moveTo(gx + 0.5, 0);
      ctx.lineTo(gx + 0.5, POSTER_HEIGHT);
    }
    for (var gy = 0; gy <= POSTER_HEIGHT; gy += 40) {
      ctx.moveTo(0, gy + 0.5);
      ctx.lineTo(POSTER_WIDTH, gy + 0.5);
    }
    ctx.stroke();

    // 1.5px 精密标尺框 + 四角定位角标
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = POSTER_INK;
    ctx.strokeRect(40, 40, POSTER_WIDTH - 80, POSTER_HEIGHT - 80);
    posterCorners(ctx, 40, 40, POSTER_WIDTH - 80, POSTER_HEIGHT - 80);

    // 陶土朱红主标题块
    ctx.fillStyle = POSTER_CLAY;
    ctx.fillRect(90, 90, 900, 300);
    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "800 30px " + POSTER_FONT;
    ctx.fillText("CONTEST RADAR · 竞赛雷达", 134, 152);
    ctx.font = "900 150px " + POSTER_FONT;
    ctx.fillText("找队友", 128, 322);
    ctx.fillStyle = POSTER_GOLD;
    ctx.fillRect(134, 348, 160, 6);

    // 石板蓝战术标尺
    ctx.fillStyle = POSTER_SLATE;
    ctx.fillRect(90, 410, 900, 76);
    ctx.fillStyle = "#FFFFFF";
    for (var tick = 0; tick <= 60; tick += 1) {
      var major = tick % 5 === 0;
      ctx.fillRect(90 + tick * 15, major ? 410 : 418, 1.5, major ? 22 : 14);
    }
    ctx.font = "800 30px " + POSTER_FONT;
    ctx.textAlign = "left";
    ctx.fillText("竞赛雷达 · 组队卡", 134, 470);
    ctx.textAlign = "right";
    ctx.fillText("TEAM UP", 946, 470);

    var cursor = 520;
    cursor = posterSection(ctx, cursor, "目标赛事", contest, 56, 2);
    cursor = posterSection(ctx, cursor, "分工缺口", gap, 64, 2);
    posterSection(ctx, cursor, "联系方式 / 备注", reach, 42, 2);

    ctx.textAlign = "center";
    ctx.font = "700 24px " + POSTER_FONT;
    ctx.fillStyle = POSTER_MUTED;
    ctx.fillText("Contest Radar · 竞赛雷达｜具体时间一律以官网当年通知为准", POSTER_WIDTH / 2, 1276);
  }

  function posterFileName(title) {
    var safe = String(title || "赛事").replace(/[^\u4e00-\u9fa5A-Za-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "");
    return "找队友-" + (safe || "赛事").slice(0, 40) + ".png";
  }

  function downloadPoster() {
    var canvas = $("poster-canvas");
    drawPoster();
    var filename = posterFileName(state.poster.contest);
    if (canvas.toBlob) {
      canvas.toBlob(function (blob) {
        if (!blob) {
          toast("海报生成失败", "warn");
          return;
        }
        downloadBlob(blob, filename);
        toast("海报已生成并下载");
      }, "image/png");
      return;
    }
    var link = el("a", {
      href: canvas.toDataURL("image/png"),
      download: filename,
      class: "hidden-link"
    });
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    toast("海报已生成并下载");
  }

  function initPoster() {
    $("btn-poster-close").addEventListener("click", closePoster);
    $("poster-backdrop").addEventListener("click", closePoster);
    $("poster-form").addEventListener("submit", function (event) {
      event.preventDefault();
      downloadPoster();
    });
    ["poster-gap", "poster-contact", "poster-note"].forEach(function (id) {
      $(id).addEventListener("input", drawPoster);
    });
  }

  // ---------- 双模式启动：优先 /api，纯静态托管降级读快照 ----------

  function detectMode() {
    return api("GET", "/api/health")
      .then(function (data) {
        return data && data.status === "ok" ? "api" : "static";
      })
      .catch(function () {
        return "static";
      });
  }

  function applyModeUi() {
    if (!isStatic()) {
      return;
    }
    ["source-name", "source-url"].forEach(function (id) {
      $(id).disabled = true;
    });
    var submit = $("source-form").querySelector('button[type="submit"]');
    if (submit) {
      submit.disabled = true;
    }
  }

  function loadSnapshot() {
    return fetchSnapshot().then(function (snapshot) {
      state.meta = snapshot.catalog;
      state.catalog = snapshot.catalog.entries;
      state.statuses = snapshot.meta.statuses;
      state.targetYears = snapshot.meta.target_years;
      initFilters();
      renderMatrix();
      state.roadmap = snapshot.roadmap;
      state.roadmapTrack = snapshot.roadmap.tracks[0].key;
      renderRoadmap();
      applySnapshotLive(snapshot);
      loadPlans();
      loadCustom();
      loadSources();
      renderSyncBox();
    });
  }

  // ---------- 启动 ----------

  function boot() {
    initTheme();
    initTabs();
    initShortcuts();
    initHelp();
    initPoster();
    initConflictSettings();

    $("btn-refresh-live").addEventListener("click", function () {
      loadLive(true);
    });
    $("btn-export-md").addEventListener("click", exportMarkdown);
    $("custom-form").addEventListener("submit", submitCustom);
    $("source-form").addEventListener("submit", submitSource);

    detectMode()
      .then(function (mode) {
        state.mode = mode;
        applyModeUi();
        if (mode === "static") {
          return loadSnapshot();
        }
        loadSyncMeta();
        return api("GET", "/api/catalog").then(function (data) {
          state.meta = data;
          state.catalog = data.entries;
          initFilters();
          renderMatrix();
          return Promise.all([loadPlans(), loadCustom(), loadSources(), loadLive(false), loadRoadmap()]);
        });
      })
      .catch(function (err) {
        toast("初始化失败：" + err.message, "warn");
      });

    window.addEventListener("resize", function () {
      if (roadmapResizeTimer) {
        window.clearTimeout(roadmapResizeTimer);
      }
      roadmapResizeTimer = window.setTimeout(function () {
        if ($("panel-roadmap").classList.contains("is-active")) {
          renderRoadmap();
        }
      }, 200);
    });

    window.setInterval(tickCountdowns, 1000);
    window.setInterval(loadSyncMeta, 60000);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
