// RecentLogs.js
// Near real-time feed of the latest activity (attendance + failed scans).
// Horizontal layout showing 5 items per screen; horizontal scroll for more.
// Shows a floating face preview on hover, anchored to the hovered card.

import React, { useEffect, useMemo, useRef, useState, useCallback } from 'react';
import './RecentLogs.css';

const API_BASE = 'http://localhost:8000';
const POLL_INTERVAL_MS = 5000;
const MAX_LOGS = 30;

function buildImageUrl(imagePath) {
  if (!imagePath) return null;
  if (/^https?:\/\//i.test(imagePath)) return imagePath;
  if (imagePath.startsWith('/')) return `${API_BASE}${imagePath}`;
  if (imagePath.startsWith('static/') || imagePath.startsWith('database/')) {
    return `${API_BASE}/${imagePath}`;
  }
  return `${API_BASE}/static/images/${imagePath}`;
}

function formatTime(ts) {
  if (!ts) return '';
  try {
    const d = new Date(ts);
    if (Number.isNaN(d.getTime())) return ts;
    const now = new Date();
    const sameDay =
      d.getFullYear() === now.getFullYear() &&
      d.getMonth() === now.getMonth() &&
      d.getDate() === now.getDate();
    const time = d.toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
    if (sameDay) return time;
    const date = d.toLocaleDateString([], { month: 'short', day: 'numeric' });
    return `${date}, ${time}`;
  } catch {
    return ts;
  }
}

function relativeTime(ts) {
  if (!ts) return '';
  const d = new Date(ts);
  if (Number.isNaN(d.getTime())) return '';
  const diff = Math.max(0, Date.now() - d.getTime());
  const s = Math.floor(diff / 1000);
  if (s < 10) return 'just now';
  if (s < 60) return `${s}s ago`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h ago`;
  const days = Math.floor(h / 24);
  return `${days}d ago`;
}

function RoleBadge({ role }) {
  if (!role) {
    return <span className="rl-badge rl-badge-unknown">Unknown</span>;
  }
  const normalized = String(role).toLowerCase();
  const label = normalized.charAt(0).toUpperCase() + normalized.slice(1);
  const cls =
    normalized === 'student'
      ? 'rl-badge-student'
      : normalized === 'staff'
        ? 'rl-badge-staff'
        : 'rl-badge-unknown';
  return <span className={`rl-badge ${cls}`}>{label}</span>;
}

function StatusPill({ log }) {
  const isSuccess = log.success === true;
  const label = log.status || (isSuccess ? 'SUCCESS' : 'FAILED');
  return (
    <span
      className={`rl-status ${isSuccess ? 'rl-status-success' : 'rl-status-failed'}`}
    >
      <span className="rl-status-dot" />
      {label}
    </span>
  );
}

// Helpers that identify a successful log row by its action type.
// The backend exposes either `log_type` ('time_in' | 'time_out' | 'failed')
// or the human-readable `status` ('TIME IN' | 'TIME OUT' | 'FAILED').
// We check both so the UI works during rolling deploys.
const isEntryLog = (l) =>
  l && l.success && (
    l.log_type === 'time_in' ||
    String(l.status || '').toUpperCase() === 'TIME IN'
  );

const isExitLog = (l) =>
  l && l.success && (
    l.log_type === 'time_out' ||
    String(l.status || '').toUpperCase() === 'TIME OUT'
  );

/**
 * Apply the active summary-card filter to the raw logs feed.
 *
 * Filter keys (match the dashboard stat cards):
 *   'logs'     → all successful attendance (TIME IN + TIME OUT)
 *   'entries'  → successful TIME IN records only        ("Entry Logs")
 *   'exit'     → successful TIME OUT records only       ("Exit Logs")
 *   'students' → TIME IN records for role === 'student'
 *   'staff'    → TIME IN records for role === 'staff'
 *   'failed'   → failed scan attempts only
 */
function applyFilter(logs, filter) {
  if (!Array.isArray(logs)) return [];
  switch (filter) {
    case 'entries':
      return logs.filter(isEntryLog);
    case 'exit':
      return logs.filter(isExitLog);
    case 'students':
      return logs.filter(
        (l) => isEntryLog(l) && String(l.role || '').toLowerCase() === 'student'
      );
    case 'staff':
      return logs.filter(
        (l) => isEntryLog(l) && String(l.role || '').toLowerCase() === 'staff'
      );
    case 'failed':
      return logs.filter((l) => !l.success);
    case 'logs':
    default:
      // "Total Logs" = only successful attendance (entry + exit).
      return logs.filter((l) => l && l.success);
  }
}

// Human-readable headline shown above the recent-logs strip.
const FILTER_LABELS = {
  logs: 'All attendance (Entry + Exit)',
  entries: 'Entry Logs',
  exit: 'Exit Logs',
  students: 'Student Entry Logs',
  staff: 'Staff Entry Logs',
  failed: 'Failed scans only',
};

function RecentLogs({ refreshTrigger, filter = 'logs' }) {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [hovered, setHovered] = useState(null);
  const [, forceTick] = useState(0);
  const mountedRef = useRef(true);

  // Ref to the horizontal scroll container so we can auto-scroll the newest
  // entry back into view whenever the feed updates. This way the user never
  // has to manually drag to see the most recent TIME IN / TIME OUT / failed
  // event — the strip always snaps back to the start.
  const stripRef = useRef(null);

  // Track the id of the most recent log we've seen so we only auto-scroll
  // when the feed actually changes (not on every re-render).
  const lastTopIdRef = useRef(null);

  const fetchLogs = useCallback(async () => {
    try {
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 8000);
      const res = await fetch(
        `${API_BASE}/get_recent_logs?limit=${MAX_LOGS}`,
        { signal: controller.signal }
      );
      clearTimeout(timeout);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      if (!mountedRef.current) return;
      setLogs(Array.isArray(data.logs) ? data.logs : []);
      setError(null);
    } catch (err) {
      if (err.name === 'AbortError') return;
      if (!mountedRef.current) return;
      setError('Unable to load recent logs');
    } finally {
      if (mountedRef.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    fetchLogs();
    const interval = setInterval(fetchLogs, POLL_INTERVAL_MS);
    return () => {
      mountedRef.current = false;
      clearInterval(interval);
    };
  }, [fetchLogs]);

  useEffect(() => {
    if (refreshTrigger === undefined) return;
    fetchLogs();
  }, [refreshTrigger, fetchLogs]);

  useEffect(() => {
    const tick = setInterval(() => forceTick((n) => n + 1), 30000);
    return () => clearInterval(tick);
  }, []);

  const filteredLogs = useMemo(() => applyFilter(logs, filter), [logs, filter]);

  // Auto-scroll the strip to the left edge whenever the newest item changes
  // OR when the active filter changes. Backend returns logs newest-first, so
  // `scrollLeft = 0` puts the newest card in view. We skip if the user is
  // actively hovering a card (avoids yanking the preview out from under the
  // cursor mid-inspection).
  useEffect(() => {
    const topId = filteredLogs[0]?.id ?? null;
    if (topId === lastTopIdRef.current) return;
    lastTopIdRef.current = topId;

    const el = stripRef.current;
    if (!el) return;
    if (hovered) return;

    // rAF ensures the DOM has painted the new item before we scroll.
    const raf = requestAnimationFrame(() => {
      try {
        el.scrollTo({ left: 0, behavior: 'smooth' });
      } catch {
        el.scrollLeft = 0;
      }
    });
    return () => cancelAnimationFrame(raf);
  }, [filteredLogs, hovered]);

  // When the filter key changes, also snap to the start immediately (even if
  // hovered) so the newly-filtered list is visible right away.
  useEffect(() => {
    const el = stripRef.current;
    if (!el) return;
    try {
      el.scrollTo({ left: 0, behavior: 'auto' });
    } catch {
      el.scrollLeft = 0;
    }
  }, [filter]);

  const handleMouseEnter = (e, log) => {
    const rect = e.currentTarget.getBoundingClientRect();
    setHovered({
      log,
      anchorTop: rect.top,
      anchorLeft: rect.left,
      anchorWidth: rect.width,
      anchorHeight: rect.height,
    });
  };

  const handleMouseLeave = () => setHovered(null);

  const renderPreview = () => {
    if (!hovered || !hovered.log) return null;
    const src = buildImageUrl(hovered.log.image_path);
    if (!src) return null;

    const previewWidth = 260;
    const previewHeight = 340;
    const viewportWidth = window.innerWidth;
    const viewportHeight = window.innerHeight;
    const margin = 16;

    // Horizontal layout: prefer ABOVE the card, centered horizontally.
    // Fall back to BELOW if there's no room above.
    let left =
      hovered.anchorLeft + hovered.anchorWidth / 2 - previewWidth / 2;
    if (left < margin) left = margin;
    if (left + previewWidth > viewportWidth - margin) {
      left = viewportWidth - previewWidth - margin;
    }

    const spaceAbove = hovered.anchorTop;
    let top;
    if (spaceAbove >= previewHeight + margin) {
      top = hovered.anchorTop - previewHeight - margin / 2;
    } else {
      top = hovered.anchorTop + hovered.anchorHeight + margin / 2;
      if (top + previewHeight > viewportHeight - margin) {
        top = Math.max(margin, viewportHeight - previewHeight - margin);
      }
    }

    return (
      <div
        className="rl-preview"
        style={{
          top: `${top}px`,
          left: `${left}px`,
          width: `${previewWidth}px`,
        }}
        role="tooltip"
      >
        <div className="rl-preview-image-wrap">
          <img
            src={src}
            alt={`${hovered.log.full_name || 'Scanned face'} preview`}
            onError={(e) => {
              e.currentTarget.style.display = 'none';
              const sibling = e.currentTarget.nextElementSibling;
              if (sibling) sibling.style.display = 'flex';
            }}
          />
          <div className="rl-preview-fallback">
            <i className="fas fa-user" />
            <span>No image</span>
          </div>
        </div>
        <div className="rl-preview-body">
          <div className="rl-preview-name">
            {hovered.log.full_name || 'Unknown'}
          </div>
          <div className="rl-preview-meta">
            <RoleBadge role={hovered.log.role} />
            <StatusPill log={hovered.log} />
          </div>
          {hovered.log.department && (
            <div className="rl-preview-sub">{hovered.log.department}</div>
          )}
          {hovered.log.failure_reason && (
            <div className="rl-preview-reason">
              {hovered.log.failure_reason}
            </div>
          )}
          <div className="rl-preview-time">
            {formatTime(hovered.log.timestamp)}
          </div>
        </div>
      </div>
    );
  };

  const isEmpty = !loading && filteredLogs.length === 0;
  const filterLabel = FILTER_LABELS[filter] || FILTER_LABELS.total;

  return (
    <section className="recent-logs">
      <header className="rl-header">
        <div className="rl-header-left">
          <div className="" aria-hidden="true">
            <i className="" />
          </div>
          <div>
            <h2>Recent Logs</h2>
            <p>
              {filterLabel}
              {logs.length > 0 && (
                <span className="rl-count"> · {filteredLogs.length} shown</span>
              )}
            </p>
          </div>
        </div>
        <div className="rl-header-right">
          <span className={`rl-live-dot ${error ? 'rl-live-dot-error' : ''}`} />
          <span className="rl-live-label">{error ? 'Offline' : 'Live'}</span>
          <button
            type="button"
            className="rl-refresh-btn"
            onClick={fetchLogs}
            aria-label="Refresh recent logs"
            title="Refresh"
          >
            <i className="fas fa-sync-alt" />
          </button>
        </div>
      </header>

      <div
        className={`rl-strip-wrap ${isEmpty ? 'rl-strip-empty' : ''}`}
        role="region"
        aria-label="Recent gate activity"
      >
        {loading && logs.length === 0 ? (
          <div className="rl-empty">
            <div className="rl-spinner" />
            <span>Loading recent activity…</span>
          </div>
        ) : isEmpty ? (
          <div className="rl-empty">
            <i className="fas fa-inbox rl-empty-icon" />
            <span>
              {filter === 'logs'
                ? 'No recent logs yet. Activity will appear here in real time.'
                : `No records match "${filterLabel}".`}
            </span>
          </div>
        ) : (
          <ul className="rl-strip" ref={stripRef}>
            {filteredLogs.map((log) => {
              const imgUrl = buildImageUrl(log.image_path);
              const hasImage = !!imgUrl;
              return (
                <li
                  key={log.id}
                  className={`rl-card ${log.success ? 'rl-card-success' : 'rl-card-failed'}`}
                  onMouseEnter={(e) => handleMouseEnter(e, log)}
                  onMouseLeave={handleMouseLeave}
                  tabIndex={0}
                  onFocus={(e) => handleMouseEnter(e, log)}
                  onBlur={handleMouseLeave}
                >
                  <div className="rl-card-accent" />
                  <div className="rl-card-top">
                    <div className="rl-card-avatar">
                      {hasImage ? (
                        <img
                          src={imgUrl}
                          alt=""
                          onError={(e) => {
                            e.currentTarget.style.display = 'none';
                            const sibling = e.currentTarget.nextElementSibling;
                            if (sibling) sibling.style.display = 'flex';
                          }}
                        />
                      ) : null}
                      <div
                        className="rl-card-avatar-fallback"
                        style={{ display: hasImage ? 'none' : 'flex' }}
                      >
                        <i
                          className={
                            log.success ? 'fas fa-user' : 'fas fa-user-slash'
                          }
                        />
                      </div>
                    </div>
                    <StatusPill log={log} />
                  </div>
                  <div className="rl-card-name" title={log.full_name}>
                    {log.full_name || 'Unknown'}
                  </div>
                  <div className="rl-card-meta">
                    <RoleBadge role={log.role} />
                  </div>
                  {log.department && (
                    <div className="rl-card-dept" title={log.department}>
                      {log.department}
                    </div>
                  )}
                  {!log.success && log.failure_reason && (
                    <div
                      className="rl-card-reason"
                      title={log.failure_reason}
                    >
                      {log.failure_reason}
                    </div>
                  )}
                  <div className="rl-card-time">
                    <span title={formatTime(log.timestamp)}>
                      {relativeTime(log.timestamp)}
                    </span>
                    <span className="rl-card-time-abs">
                      {formatTime(log.timestamp)}
                    </span>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {renderPreview()}
    </section>
  );
}

export default RecentLogs;
