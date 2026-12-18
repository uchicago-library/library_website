/*
 * Load a LiveWhale JSON events feed and parse it into display-ready
 * events for the Workshops & Events widget. There is no DOM access, and
 * loadEvents takes fetch as a parameter, so the same code runs in the
 * browser and in Node tests.
 */
var EventsFeed = (function () {
  var TIME_ZONE = 'America/Chicago';

  var dateFormat = new Intl.DateTimeFormat('en-US', {
    timeZone: TIME_ZONE,
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });

  var dateKeyFormat = new Intl.DateTimeFormat('en-US', {
    timeZone: TIME_ZONE,
    month: '2-digit',
    day: '2-digit',
    year: 'numeric',
  });

  var weekdayFormat = new Intl.DateTimeFormat('en-US', {
    timeZone: TIME_ZONE,
    weekday: 'short',
  });

  var timeFormat = new Intl.DateTimeFormat('en-US', {
    timeZone: TIME_ZONE,
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
  });

  var NAMED_ENTITIES = {
    amp: '&',
    lt: '<',
    gt: '>',
    quot: '"',
    apos: "'",
    nbsp: ' ',
    ndash: '–',
    mdash: '—',
    lsquo: '‘',
    rsquo: '’',
    ldquo: '“',
    rdquo: '”',
    hellip: '…',
  };

  function formatParts(format, date) {
    var parts = {};
    format.formatToParts(date).forEach(function (part) {
      parts[part.type] = part.value;
    });
    return parts;
  }

  // "Nov 6, 2026"
  function formatDate(date) {
    var p = formatParts(dateFormat, date);
    return p.month + ' ' + p.day + ', ' + p.year;
  }

  // "3:00 pm"
  function formatTime(date) {
    var p = formatParts(timeFormat, date);
    return p.hour + ':' + p.minute + ' ' + p.dayPeriod.toLowerCase();
  }

  // "2026-11-06", the calendar date in Chicago, for comparisons.
  function dateKey(date) {
    var p = formatParts(dateKeyFormat, date);
    return p.year + '-' + p.month + '-' + p.day;
  }

  // Parse an ISO 8601 string, or LiveWhale's "YYYY-MM-DD HH:MM:SS" UTC form.
  function parseDate(value, isUtc) {
    if (!value) {
      return null;
    }
    var date = new Date(isUtc ? value.replace(' ', 'T') + 'Z' : value);
    return isNaN(date.getTime()) ? null : date;
  }

  function decodeEntities(text) {
    return text.replace(
      /&(#[0-9]+|#x[0-9a-f]+|[a-z]+);/gi,
      function (entity, name) {
        if (name.charAt(0) === '#') {
          var hex = name.charAt(1) === 'x' || name.charAt(1) === 'X';
          var code = parseInt(name.slice(hex ? 2 : 1), hex ? 16 : 10);
          return code > 0 && code <= 0x10ffff
            ? String.fromCodePoint(code)
            : entity;
        }
        var decoded = NAMED_ENTITIES[name.toLowerCase()];
        return decoded === undefined ? entity : decoded;
      }
    );
  }

  function cleanTitle(title) {
    return decodeEntities(String(title || ''))
      .replace(/[\r\n]/g, ' ')
      .trim();
  }

  // LiveWhale sets is_canceled to 1 on a canceled event and may start
  // its title with "CANCELED: ". Strip that prefix and add one
  // "Canceled: ", so the word appears once either way.
  function eventTitle(row) {
    var title = cleanTitle(row.title);
    var canceled =
      row.is_canceled === 1 ||
      row.is_canceled === true ||
      row.is_canceled === '1';
    if (!canceled) {
      return title;
    }
    return 'Canceled: ' + title.replace(/^cancell?ed:\s*/i, '');
  }

  /*
   * Start and end of the event a row belongs to. A multi-day event
   * comes as one row per day, and each row carries the span of the
   * whole event in repeats_start and repeats_end (UTC). A weekly
   * series also fills those fields, but each occurrence has its own
   * id and its own dates, so it is read from date_iso and date2_iso.
   */
  function rowSpan(row) {
    var seriesStart = parseDate(row.repeats_start, true);
    var seriesEnd = parseDate(row.repeats_end, true);
    if (
      !row.repeats &&
      seriesStart &&
      seriesEnd &&
      dateKey(seriesStart) !== dateKey(seriesEnd)
    ) {
      return { start: seriesStart, end: seriesEnd, timed: true };
    }
    return {
      start: parseDate(row.date_iso, false),
      end: parseDate(row.date2_iso, false),
      timed: !row.is_all_day,
    };
  }

  /*
   * Split a feed URL into the URL to request and the number of events
   * to show. LiveWhale's /max/<n> counts rows, and a multi-day event
   * has one row per day, so the limit is applied to events instead.
   */
  function parseFeedUrl(url) {
    var match = /\/max\/([0-9]+)\/?$/.exec(url);
    if (!match) {
      return { requestUrl: url, max: null };
    }
    return {
      requestUrl: url.slice(0, match.index),
      max: parseInt(match[1], 10),
    };
  }

  /*
   * The URL to request: the feed's, asking LiveWhale for each event's
   * summary and location too (response_fields), unless the feed already
   * names its fields.
   */
  function withResponseFields(url) {
    if (/\/response_fields\//.test(url)) {
      return url;
    }
    return url.replace(/\/?$/, '/response_fields/summary,location');
  }

  // Rich text as plain text: tags dropped, entities decoded, spaces collapsed.
  function plainText(html) {
    return decodeEntities(String(html || '').replace(/<[^>]*>/g, ' '))
      .replace(/\s+/g, ' ')
      .trim();
  }

  /*
   * Turn LiveWhale JSON into a sorted list of events to display.
   *
   * Each event has title, name, link, weekday, month, day, startDate,
   * startTime, endDate, endTime, multiDay, online, summary and location
   * (plain text; empty unless the feed was asked for them). The title is the name
   * after the start date; weekday ("Fri"), month ("Nov") and day ("6") are
   * the start date's, for a date badge. Missing values are empty strings. The title of a
   * canceled event starts with "Canceled: " after the date. Events that
   * have ended before today, or that start more than a year from now,
   * are left out. options.max limits the number of events.
   */
  function parseEvents(feed, now, options) {
    var rows = feed && Array.isArray(feed.data) ? feed.data : [];
    var max = options && options.max != null ? options.max : null;
    var today = dateKey(now);
    var lastDay = Number(today.slice(0, 4)) + 1 + today.slice(4);
    var seen = {};
    var events = [];

    rows.forEach(function (row) {
      if (!row || seen[row.id]) {
        return;
      }
      seen[row.id] = true;

      var span = rowSpan(row);
      if (!span.start) {
        return;
      }
      var startDay = dateKey(span.start);
      var endDay = span.end ? dateKey(span.end) : startDay;
      if (endDay < today || startDay > lastDay) {
        return;
      }

      var startDate = formatDate(span.start);
      var endDate = span.end ? formatDate(span.end) : '';
      var startParts = formatParts(dateFormat, span.start);
      var name = eventTitle(row);
      events.push({
        sortKey: span.start.getTime(),
        title: startDate + ': ' + name,
        name: name,
        link: typeof row.url === 'string' ? row.url : '',
        weekday: weekdayFormat.format(span.start),
        month: startParts.month,
        day: startParts.day,
        startDate: startDate,
        startTime: span.timed ? formatTime(span.start) : '',
        endDate: endDate,
        endTime: span.timed && span.end ? formatTime(span.end) : '',
        multiDay: endDate !== '' && endDate !== startDate,
        online: Boolean(row.is_online),
        summary: plainText(row.summary),
        location: plainText(row.location),
      });
    });

    events.sort(function (a, b) {
      return a.sortKey - b.sortKey;
    });
    if (max !== null) {
      events = events.slice(0, max);
    }
    return events.map(function (event) {
      delete event.sortKey;
      return event;
    });
  }

  // Only http and https links are rendered.
  function isSafeLink(url) {
    return /^https?:\/\//i.test(url || '');
  }

  /*
   * Fetch a feed with fetchFn and parse it with parseEvents. If the
   * request fails, gets a non-2xx response or invalid JSON, or takes
   * longer than timeoutMs, log the request URL and the reason with
   * console.error and resolve to an empty list.
   */
  function loadEvents(fetchFn, feedUrl, now, timeoutMs) {
    var request = parseFeedUrl(feedUrl);
    var controller = new AbortController();
    var timeout = setTimeout(function () {
      controller.abort();
    }, timeoutMs);

    return fetchFn(withResponseFields(request.requestUrl), {
      signal: controller.signal,
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error('HTTP ' + response.status);
        }
        return response.json();
      })
      .then(function (data) {
        return parseEvents(data, now, { max: request.max });
      })
      .catch(function (error) {
        var reason = controller.signal.aborted
          ? 'timed out after ' + timeoutMs + ' ms'
          : String(error);
        console.error(
          'Could not load events from ' + request.requestUrl + ': ' + reason
        );
        return [];
      })
      .then(function (events) {
        clearTimeout(timeout);
        return events;
      });
  }

  return {
    parseFeedUrl: parseFeedUrl,
    withResponseFields: withResponseFields,
    parseEvents: parseEvents,
    loadEvents: loadEvents,
    isSafeLink: isSafeLink,
    decodeEntities: decodeEntities,
  };
})();

if (typeof module !== 'undefined' && module.exports) {
  module.exports = EventsFeed;
}
