// 纯逻辑核心的离线探针：由 Python 测试拼接 static/core.js 后交给 Windows Script Host 执行。
// 只回显 ASCII 的 name=value，由 Python 侧做全部断言。
var core = ContestRadarCore;
var args = WScript.Arguments;

function arg(index, fallback) {
  return args.length > index ? Number(args(index)) : fallback;
}

function ascii(text) {
  var out = "";
  var index = 0;
  for (index = 0; index < text.length; index += 1) {
    var code = text.charCodeAt(index);
    if (code >= 32 && code <= 126 && code !== 61) {
      out += text.charAt(index);
    } else {
      var hex = code.toString(16);
      while (hex.length < 4) {
        hex = "0" + hex;
      }
      out += "\\u" + hex;
    }
  }
  return out;
}

function report(name, value) {
  WScript.Echo(name + "=" + ascii(String(value)));
}

function reportNullOrText(name, value) {
  report(name, value === null ? "<null>" : oneLine(value));
}

function oneLine(text) {
  return String(text).replace(/\r/g, "<CR>").replace(/\n/g, "<LF>");
}

function localTs(year, month, day, hour, minute) {
  return Math.floor(new Date(year, month - 1, day, hour, minute, 0, 0).getTime() / 1000);
}

function boolText(value) {
  return value ? "true" : "false";
}

function describeWindow(window) {
  if (window === null) {
    return "<null>";
  }
  return window.days.join(",") + "|" + window.start + "|" + window.end;
}

// ---------- 不可用时段的规范化 ----------

report("window.default", describeWindow(core.defaultWindow()));
report("window.dedup", describeWindow(core.normalizeWindow({ days: [5, 5, 2], start: 9, end: 12 })));
report("window.empty_days", describeWindow(core.normalizeWindow({ days: [], start: 10, end: 18 })));
report("window.bad_day", describeWindow(core.normalizeWindow({ days: [9], start: 10, end: 18 })));
report("window.bad_order", describeWindow(core.normalizeWindow({ days: [5], start: 18, end: 10 })));
report("window.bad_start", describeWindow(core.normalizeWindow({ days: [5], start: -1, end: 18 })));
report("window.bad_end", describeWindow(core.normalizeWindow({ days: [5], start: 10, end: 25 })));
report("window.bad_type", describeWindow(core.normalizeWindow("not-a-window")));
report("window.null", describeWindow(core.normalizeWindow(null)));
report("label.default", core.windowLabel(core.defaultWindow()));
report("label.multi", core.windowLabel({ days: [0, 2], start: 9, end: 12 }));
report("label.none", core.windowLabel(null));

// ---------- 冲突判定（含跨天与边界） ----------

var DEFAULT_WINDOW = core.defaultWindow();
var MON_WED_WINDOW = { days: [0, 2], start: 9, end: 12 };
var ALL_DAY_WINDOW = { days: [5], start: 0, end: 24 };

function conflictCase(group, window, key, year, month, day, hour, minute, duration) {
  var ts = localTs(year, month, day, hour, minute);
  var result = core.hasConflict(ts, duration, window);
  report("conflict." + group + "." + key, ts + ":" + duration + ":" + boolText(result));
}

conflictCase("default", DEFAULT_WINDOW, "inside", 2026, 1, 3, 12, 0, 7200);
conflictCase("default", DEFAULT_WINDOW, "ends_at_window_start", 2026, 1, 3, 9, 0, 3600);
conflictCase("default", DEFAULT_WINDOW, "last_hour", 2026, 1, 3, 17, 0, 3600);
conflictCase("default", DEFAULT_WINDOW, "starts_at_window_end", 2026, 1, 3, 18, 0, 3600);
conflictCase("default", DEFAULT_WINDOW, "friday_into_saturday", 2026, 1, 2, 23, 0, 43200);
conflictCase("default", DEFAULT_WINDOW, "full_day_span", 2026, 1, 3, 8, 0, 86400);
conflictCase("default", DEFAULT_WINDOW, "sunday", 2026, 1, 4, 10, 0, 7200);
conflictCase("default", DEFAULT_WINDOW, "zero_duration", 2026, 1, 3, 12, 0, 0);
conflictCase("default", DEFAULT_WINDOW, "exact_window", 2026, 1, 3, 10, 0, 28800);
conflictCase("default", DEFAULT_WINDOW, "two_min_before", 2026, 1, 3, 9, 58, 120);
conflictCase("default", DEFAULT_WINDOW, "two_min_before_end", 2026, 1, 3, 17, 58, 120);
conflictCase("default", DEFAULT_WINDOW, "one_min_before_end", 2026, 1, 3, 17, 59, 120);
conflictCase("default", DEFAULT_WINDOW, "friday_morning", 2026, 1, 2, 9, 0, 7200);
conflictCase("default", DEFAULT_WINDOW, "window_first_minute", 2026, 1, 3, 10, 0, 60);
conflictCase("default", DEFAULT_WINDOW, "three_day_span", 2026, 1, 1, 0, 0, 259200);

conflictCase("monwed", MON_WED_WINDOW, "monday_inside", 2026, 1, 5, 10, 0, 3600);
conflictCase("monwed", MON_WED_WINDOW, "wednesday_tail", 2026, 1, 7, 11, 30, 3600);
conflictCase("monwed", MON_WED_WINDOW, "tuesday", 2026, 1, 6, 10, 0, 3600);
conflictCase("monwed", MON_WED_WINDOW, "monday_after_window", 2026, 1, 5, 12, 0, 3600);
conflictCase("monwed", MON_WED_WINDOW, "sunday_into_monday", 2026, 1, 4, 23, 0, 43200);
conflictCase("monwed", MON_WED_WINDOW, "monday_before_window", 2026, 1, 5, 8, 0, 3600);
conflictCase("monwed", MON_WED_WINDOW, "zero_duration", 2026, 1, 7, 12, 0, 0);
conflictCase("monwed", MON_WED_WINDOW, "exact_window", 2026, 1, 7, 9, 0, 10800);
conflictCase("monwed", MON_WED_WINDOW, "saturday", 2026, 1, 3, 10, 0, 3600);

conflictCase("allday", ALL_DAY_WINDOW, "midnight_start", 2026, 1, 3, 0, 0, 3600);
conflictCase("allday", ALL_DAY_WINDOW, "crosses_midnight", 2026, 1, 2, 23, 59, 120);
conflictCase("allday", ALL_DAY_WINDOW, "sunday_midnight", 2026, 1, 4, 0, 0, 3600);
conflictCase("allday", ALL_DAY_WINDOW, "late_evening", 2026, 1, 3, 23, 30, 3600);

// ---------- 整份载荷重算（含空赛程降级） ----------

var upcomingItem = {
  key: "codeforces-200",
  title: "Upcoming Round",
  url: "https://codeforces.com/contest/200",
  start_ts: localTs(2026, 1, 3, 12, 0),
  duration_s: 7200,
  date_known: true,
  conflict: false,
  conflict_window: "服务端默认值"
};
var recentItem = {
  key: "codeforces-101",
  title: "Recent Round",
  url: "https://codeforces.com/contest/101",
  start_ts: localTs(2026, 1, 3, 12, 0),
  duration_s: 7200,
  date_known: true,
  conflict: false,
  conflict_window: "服务端默认值"
};
var undatedItem = {
  key: "rss-feed-0",
  title: "待确认条目",
  url: "https://example.org/feed",
  start_ts: null,
  duration_s: null,
  date_known: false,
  conflict: false,
  conflict_window: "服务端默认值"
};
var payload = {
  generated_at: 1767434400,
  upcoming: [upcomingItem],
  recent: [recentItem],
  undated: [undatedItem],
  errors: []
};

var stamped = core.applyConflictWindow(payload, DEFAULT_WINDOW);
report("apply.upcoming_conflict", boolText(stamped.upcoming[0].conflict));
report("apply.upcoming_window", stamped.upcoming[0].conflict_window);
report("apply.recent_conflict", boolText(stamped.recent[0].conflict));
report("apply.undated_conflict", boolText(stamped.undated[0].conflict));
report("apply.undated_window", stamped.undated[0].conflict_window);
report("apply.input_untouched", boolText(payload.upcoming[0].conflict === false &&
  payload.upcoming[0].conflict_window === "服务端默认值"));
report("apply.other_keys_kept", boolText(stamped.generated_at === 1767434400 &&
  stamped.errors.length === 0));

var restamped = core.applyConflictWindow(payload, MON_WED_WINDOW);
report("apply.custom_window_clears_conflict", boolText(restamped.upcoming[0].conflict === false));
report("apply.custom_window_label", restamped.upcoming[0].conflict_window);

var emptyPayload = { generated_at: 1, upcoming: [], recent: [], undated: [], errors: [] };
var emptyStamped = core.applyConflictWindow(emptyPayload, DEFAULT_WINDOW);
report("apply.empty_upcoming", emptyStamped.upcoming.length);
report("apply.empty_recent", emptyStamped.recent.length);
report("apply.empty_undated", emptyStamped.undated.length);
report("apply.null_payload", core.applyConflictWindow(null, DEFAULT_WINDOW) === null ? "<null>" : "<object>");

// ---------- .ics 导出 ----------

var START_TS = arg(0, localTs(2026, 1, 3, 12, 0));
var DURATION_S = arg(1, 7200);
var NOW_TS = arg(2, localTs(2026, 1, 3, 9, 0));

function icsItem(overrides) {
  var item = {
    key: "codeforces-200",
    source_name: "Codeforces 公开 API",
    title: "Codeforces Round 1024 (Div. 2)",
    url: "https://codeforces.com/contest/200",
    start_ts: START_TS,
    duration_s: DURATION_S,
    duration_text: "2 小时",
    date_known: true
  };
  for (var name in overrides) {
    if (Object.prototype.hasOwnProperty.call(overrides, name)) {
      item[name] = overrides[name];
    }
  }
  return item;
}

report("ics.can_export_ok", boolText(core.canExportIcs(icsItem({}))));
report("ics.can_export_no_start", boolText(core.canExportIcs(icsItem({ start_ts: null }))));
report("ics.can_export_zero_duration", boolText(core.canExportIcs(icsItem({ duration_s: 0 }))));
report("ics.can_export_undated", boolText(core.canExportIcs(icsItem({ date_known: false }))));
report("ics.can_export_null", boolText(core.canExportIcs(null)));
reportNullOrText("ics.undated_build", core.buildIcs(icsItem({ date_known: false }), NOW_TS));

reportNullOrText("ics.basic", core.buildIcs(icsItem({}), NOW_TS));
reportNullOrText("ics.escaped", core.buildIcs(icsItem({
  title: "Round #1, a;b\\c\nnext line\r\nthird"
}), NOW_TS));
reportNullOrText("ics.long_title", core.buildIcs(icsItem({
  title: "Codeforces Round 1024 (Div. 2) with a deliberately long extra suffix " +
    "that must be folded at seventy five octets"
}), NOW_TS));
reportNullOrText("ics.cjk_title", core.buildIcs(icsItem({
  title: "Codeforces 第 1024 场（Div. 2）—— 这是一条足以触发折行的超长中文标题，用于验证 UTF-8 多字节序列不会被折断"
}), NOW_TS));
reportNullOrText("ics.bad_url", core.buildIcs(icsItem({
  url: "javascript:alert(1)"
}), NOW_TS));
reportNullOrText("ics.no_source", core.buildIcs(icsItem({
  source_name: "",
  duration_text: ""
}), NOW_TS));

report("ics.file_name", core.icsFileName(icsItem({})));
report("ics.file_name_messy", core.icsFileName({ key: "weird key/../x" }));
report("ics.utc_epoch", core.utcStamp(0));

report("escape.plain", core.escapeIcsText("Round 1024"));
report("escape.special", core.escapeIcsText("a,b;c\\d"));
report("escape.newline", core.escapeIcsText("a\nb\r\nc\rd"));
report("escape.null", core.escapeIcsText(null));

report("utf8.ascii", core.utf8Length("abc"));
report("utf8.two_byte", core.utf8Length("\u00e9"));
report("utf8.cjk", core.utf8Length("\u5468"));
report("utf8.surrogate", core.utf8Length("\ud83d\ude00"));

report("fold.short", core.foldIcsLine("SUMMARY:short"));
report("fold.exact", core.foldIcsLine("SUMMARY:" + "0123456789".slice(0, 0) + repeat("a", 67)));
reportNullOrText("fold.long", core.foldIcsLine("SUMMARY:" + repeat("b", 200)));
reportNullOrText("fold.cjk", core.foldIcsLine("SUMMARY:" + repeat("\u5468", 60)));

function repeat(text, times) {
  var out = "";
  var index = 0;
  for (index = 0; index < times; index += 1) {
    out += text;
  }
  return out;
}

WScript.Echo("done=1");
