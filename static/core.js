(function (root) {
  // 冲突时段计算与 RFC 5545 日历文件生成。
  // 不依赖 DOM，浏览器与离线测试脚本都能直接加载。
  var WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"];
  var DEFAULT_WINDOW = { days: [5], start: 10, end: 18 };
  var ICS_PRODID = "-//Contest Radar//Live Contest Calendar//CN";
  var ICS_FOLD_OCTETS = 75;
  var MAX_SPAN_DAYS = 400;

  function pad2(value) {
    return value < 10 ? "0" + value : String(value);
  }

  function isInt(value) {
    return typeof value === "number" && isFinite(value) && Math.floor(value) === value;
  }

  function containsInt(list, value) {
    var index = 0;
    for (index = 0; index < list.length; index += 1) {
      if (list[index] === value) {
        return true;
      }
    }
    return false;
  }

  // ---------- 个人不可用时段 ----------

  function defaultWindow() {
    return { days: [5], start: 10, end: 18 };
  }

  function normalizeWindow(raw) {
    if (!raw || typeof raw !== "object") {
      return null;
    }
    var days = raw.days;
    if (!days || typeof days.length !== "number") {
      return null;
    }
    var picked = [];
    var index = 0;
    for (index = 0; index < days.length; index += 1) {
      var day = days[index];
      if (!isInt(day) || day < 0 || day > 6) {
        return null;
      }
      if (!containsInt(picked, day)) {
        picked.push(day);
      }
    }
    if (!picked.length) {
      return null;
    }
    picked.sort(function (left, right) {
      return left - right;
    });
    var start = raw.start;
    var end = raw.end;
    if (!isInt(start) || !isInt(end)) {
      return null;
    }
    if (start < 0 || start > 23 || end < 1 || end > 24 || start >= end) {
      return null;
    }
    return { days: picked, start: start, end: end };
  }

  function windowLabel(window) {
    if (!window) {
      return "未设置";
    }
    var names = [];
    var index = 0;
    for (index = 0; index < window.days.length; index += 1) {
      names.push(WEEKDAYS[window.days[index]]);
    }
    return names.join("、") + " " + pad2(window.start) + ":00–" + pad2(window.end) + ":00";
  }

  // [start, start + duration) 与任一不可用星期窗口是否重叠（半开区间，与服务端口径一致）
  function hasConflict(startTs, durationS, window) {
    if (!window || !isInt(startTs)) {
      return false;
    }
    var duration = Math.floor(durationS);
    if (!(duration > 0)) {
      return false;
    }
    var startMs = startTs * 1000;
    var endMs = startMs + duration * 1000;
    var cursor = new Date(startMs);
    cursor.setHours(0, 0, 0, 0);
    var last = new Date(endMs - 1);
    last.setHours(0, 0, 0, 0);
    var guard = 0;
    while (cursor.getTime() <= last.getTime() && guard < MAX_SPAN_DAYS) {
      var weekday = (cursor.getDay() + 6) % 7;
      if (containsInt(window.days, weekday)) {
        var windowStart = new Date(cursor.getFullYear(), cursor.getMonth(), cursor.getDate(),
          window.start, 0, 0, 0);
        var windowEnd = new Date(cursor.getFullYear(), cursor.getMonth(), cursor.getDate(),
          window.end, 0, 0, 0);
        if (startMs < windowEnd.getTime() && endMs > windowStart.getTime()) {
          return true;
        }
      }
      cursor = new Date(cursor.getFullYear(), cursor.getMonth(), cursor.getDate() + 1);
      guard += 1;
    }
    return false;
  }

  function restampItems(items, window, label) {
    var out = [];
    if (!items || typeof items.length !== "number") {
      return out;
    }
    var index = 0;
    for (index = 0; index < items.length; index += 1) {
      var item = items[index];
      if (!item || typeof item !== "object") {
        out.push(item);
        continue;
      }
      var copy = {};
      for (var key in item) {
        if (Object.prototype.hasOwnProperty.call(item, key)) {
          copy[key] = item[key];
        }
      }
      var dated = copy.date_known !== false && isInt(copy.start_ts);
      copy.conflict = dated ? hasConflict(copy.start_ts, copy.duration_s, window) : false;
      copy.conflict_window = label;
      out.push(copy);
    }
    return out;
  }

  // 用当前时段重算整份赛程载荷的冲突标记，不修改入参
  function applyConflictWindow(payload, window) {
    if (!payload || typeof payload !== "object") {
      return payload;
    }
    var out = {};
    for (var key in payload) {
      if (Object.prototype.hasOwnProperty.call(payload, key)) {
        out[key] = payload[key];
      }
    }
    var label = windowLabel(window);
    out.upcoming = restampItems(payload.upcoming, window, label);
    out.recent = restampItems(payload.recent, window, label);
    out.undated = restampItems(payload.undated, window, label);
    return out;
  }

  // ---------- RFC 5545 .ics ----------

  function canExportIcs(item) {
    if (!item || typeof item !== "object") {
      return false;
    }
    if (item.date_known === false) {
      return false;
    }
    if (!isInt(item.start_ts)) {
      return false;
    }
    return isInt(item.duration_s) && item.duration_s > 0;
  }

  function escapeIcsText(text) {
    var value = text === null || text === undefined ? "" : String(text);
    return value
      .replace(/\\/g, "\\\\")
      .replace(/;/g, "\\;")
      .replace(/,/g, "\\,")
      .replace(/\r\n|\r|\n/g, "\\n");
  }

  function utf8Length(text) {
    var total = 0;
    var index = 0;
    while (index < text.length) {
      var code = text.charCodeAt(index);
      if (code < 0x80) {
        total += 1;
      } else if (code < 0x800) {
        total += 2;
      } else if (code >= 0xD800 && code <= 0xDBFF && index + 1 < text.length &&
        text.charCodeAt(index + 1) >= 0xDC00 && text.charCodeAt(index + 1) <= 0xDFFF) {
        total += 4;
        index += 1;
      } else {
        total += 3;
      }
      index += 1;
    }
    return total;
  }

  // 超过 75 字节的逻辑行按 RFC 5545 折叠，续行以单个空格开头，不切断 UTF-8 序列
  function foldIcsLine(line) {
    var text = String(line);
    if (utf8Length(text) <= ICS_FOLD_OCTETS) {
      return text;
    }
    var parts = [];
    var current = "";
    var size = 0;
    var limit = ICS_FOLD_OCTETS;
    var index = 0;
    while (index < text.length) {
      var unit = text.charAt(index);
      var width = 1;
      var code = text.charCodeAt(index);
      if (code < 0x80) {
        width = 1;
      } else if (code < 0x800) {
        width = 2;
      } else if (code >= 0xD800 && code <= 0xDBFF && index + 1 < text.length &&
        text.charCodeAt(index + 1) >= 0xDC00 && text.charCodeAt(index + 1) <= 0xDFFF) {
        unit = text.slice(index, index + 2);
        width = 4;
        index += 1;
      } else {
        width = 3;
      }
      if (size + width > limit) {
        parts.push(current);
        current = "";
        size = 0;
        limit = ICS_FOLD_OCTETS - 1;
      }
      current += unit;
      size += width;
      index += 1;
    }
    if (current) {
      parts.push(current);
    }
    return parts.join("\r\n ");
  }

  function utcStamp(epochSeconds) {
    var moment = new Date(epochSeconds * 1000);
    return String(moment.getUTCFullYear()) + pad2(moment.getUTCMonth() + 1) +
      pad2(moment.getUTCDate()) + "T" + pad2(moment.getUTCHours()) +
      pad2(moment.getUTCMinutes()) + pad2(moment.getUTCSeconds()) + "Z";
  }

  function safeHttpUrl(url) {
    if (typeof url !== "string") {
      return "";
    }
    var trimmed = url.replace(/^\s+|\s+$/g, "");
    return /^https?:\/\//i.test(trimmed) ? trimmed : "";
  }

  function icsUid(item) {
    var raw = String(item.key || item.external_id || "contest");
    var safe = raw.replace(/[^A-Za-z0-9._-]+/g, "-").replace(/^-+|-+$/g, "");
    return (safe || "contest") + "@contest-radar.local";
  }

  function icsDescription(item) {
    var parts = [];
    if (item.source_name) {
      parts.push("来源：" + item.source_name);
    }
    if (item.duration_text) {
      parts.push("时长：" + item.duration_text);
    }
    parts.push("开赛与结束时间取自源站原始时间戳，未做任何推测。");
    return parts.join("\n");
  }

  function buildIcs(item, nowTs) {
    if (!canExportIcs(item)) {
      return null;
    }
    var startTs = Math.floor(item.start_ts);
    var endTs = startTs + Math.floor(item.duration_s);
    var stamp = isInt(nowTs) ? nowTs : Math.floor(new Date().getTime() / 1000);
    var lines = [
      "BEGIN:VCALENDAR",
      "VERSION:2.0",
      "PRODID:" + ICS_PRODID,
      "CALSCALE:GREGORIAN",
      "METHOD:PUBLISH",
      "BEGIN:VEVENT",
      "UID:" + icsUid(item),
      "DTSTAMP:" + utcStamp(stamp),
      "DTSTART:" + utcStamp(startTs),
      "DTEND:" + utcStamp(endTs),
      "SUMMARY:" + escapeIcsText(item.title)
    ];
    lines.push("DESCRIPTION:" + escapeIcsText(icsDescription(item)));
    var url = safeHttpUrl(item.url);
    if (url) {
      lines.push("URL:" + url);
    }
    lines.push("END:VEVENT");
    lines.push("END:VCALENDAR");

    var folded = [];
    var index = 0;
    for (index = 0; index < lines.length; index += 1) {
      folded.push(foldIcsLine(lines[index]));
    }
    return folded.join("\r\n") + "\r\n";
  }

  function icsFileName(item) {
    var raw = String((item && item.key) || "contest");
    var safe = raw.replace(/[^A-Za-z0-9._-]+/g, "-").replace(/^-+|-+$/g, "");
    return "contest-" + (safe || "contest") + ".ics";
  }

  var api = {
    WEEKDAYS: WEEKDAYS,
    DEFAULT_WINDOW: DEFAULT_WINDOW,
    ICS_PRODID: ICS_PRODID,
    defaultWindow: defaultWindow,
    normalizeWindow: normalizeWindow,
    windowLabel: windowLabel,
    hasConflict: hasConflict,
    applyConflictWindow: applyConflictWindow,
    canExportIcs: canExportIcs,
    escapeIcsText: escapeIcsText,
    utf8Length: utf8Length,
    foldIcsLine: foldIcsLine,
    utcStamp: utcStamp,
    buildIcs: buildIcs,
    icsFileName: icsFileName
  };

  if (typeof module !== "undefined" && module && module.exports) {
    module.exports = api;
  }
  if (root) {
    root.ContestRadarCore = api;
  }
})(typeof window !== "undefined" ? window : (typeof globalThis !== "undefined" ? globalThis : this));
