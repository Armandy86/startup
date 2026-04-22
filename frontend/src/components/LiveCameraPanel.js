// LiveCameraPanel.js
//
// A lightweight inline camera preview that can be toggled on from the
// dashboard. Completely independent from the existing popup-window camera
// used by the RFID + face-recognition flow — this panel is purely visual
// (preview only, no recognition requests) so it never interferes with
// attendance processing.
//
// Props:
//   open (bool)     : whether the panel should be shown and the webcam active
//   onClose (func)  : optional handler when the user presses the close button

import React, { useEffect, useRef, useState } from 'react';
import './LiveCameraPanel.css';

function LiveCameraPanel({ open, onClose }) {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const [error, setError] = useState(null);
  const [isStarting, setIsStarting] = useState(false);

  // Start/stop the camera stream strictly in response to the `open` prop.
  // When `open` flips to false (or the component unmounts), fully release
  // the camera track so the webcam light turns off.
  useEffect(() => {
    let cancelled = false;

    const stopStream = () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
        streamRef.current = null;
      }
      if (videoRef.current) {
        videoRef.current.srcObject = null;
      }
    };

    const startStream = async () => {
      setError(null);
      setIsStarting(true);
      try {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
          throw new Error('Camera API not supported in this browser');
        }
        const stream = await navigator.mediaDevices.getUserMedia({
          video: {
            width: { ideal: 640 },
            height: { ideal: 480 },
            facingMode: 'user',
          },
          audio: false,
        });
        if (cancelled) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
        }
      } catch (err) {
        if (cancelled) return;
        const msg =
          err && err.name === 'NotAllowedError'
            ? 'Camera permission denied. Allow access and try again.'
            : err && err.name === 'NotFoundError'
              ? 'No camera detected on this device.'
              : `Unable to start camera: ${err.message || err.name || 'Unknown error'}`;
        setError(msg);
      } finally {
        if (!cancelled) setIsStarting(false);
      }
    };

    if (open) {
      startStream();
    } else {
      stopStream();
    }

    return () => {
      cancelled = true;
      stopStream();
    };
  }, [open]);

  if (!open) return null;

  return (
    <aside className="live-camera-panel" aria-label="Live camera preview">
      <div className="lcp-header">
        <div className="lcp-title">
          <span className="lcp-live-dot" aria-hidden="true" />
          <span>Live Camera</span>
        </div>
        {typeof onClose === 'function' && (
          <button
            type="button"
            className="lcp-close"
            onClick={onClose}
            title="Hide live camera"
            aria-label="Hide live camera"
          >
            <i className="fas fa-times" />
          </button>
        )}
      </div>

      <div className="lcp-video-wrap">
        <video
          ref={videoRef}
          className="lcp-video"
          autoPlay
          playsInline
          muted
        />
        <div className="lcp-corner tl" />
        <div className="lcp-corner tr" />
        <div className="lcp-corner bl" />
        <div className="lcp-corner br" />
        {isStarting && !error && (
          <div className="lcp-overlay">
            <div className="lcp-spinner" />
            <span>Starting camera…</span>
          </div>
        )}
        {error && (
          <div className="lcp-overlay lcp-overlay-error">
            <i className="fas fa-video-slash lcp-error-icon" />
            <span>{error}</span>
          </div>
        )}
      </div>

      <div className="lcp-footer">
        <span className="lcp-footer-hint">
          <i className="fas fa-info-circle" /> Preview only — does not affect
          attendance scanning.
        </span>
      </div>
    </aside>
  );
}

export default LiveCameraPanel;
