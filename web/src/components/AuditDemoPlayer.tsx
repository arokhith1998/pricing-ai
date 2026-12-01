"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  DEMO_CHAPTERS,
  DEMO_DURATION,
  DEMO_POSTER_SRC,
  DEMO_SYNTHETIC_LABEL,
  DEMO_VIDEO_SRC,
  chapterIndexAt,
  formatTime,
} from "@/app/demo/chapters";

function safePlay(v: HTMLVideoElement) {
  try {
    void v.play?.()?.catch(() => {});
  } catch {
    // Playback can be refused or unsupported; the poster and controls remain.
  }
}

type WebkitVideo = HTMLVideoElement & { webkitEnterFullscreen?: () => void };

// PK-119: immersive player for the recorded audit walkthrough. Muted autoplay
// only when the visitor has not asked for reduced motion; otherwise the poster
// and a play button. The video has no audio, so there is no mute control.
// Keys (stage focused): space or k play/pause, left/right seek 5 s, j/l seek
// 10 s, up/down chapter, f fullscreen, 0 restart. Modified keys are ignored.
export default function AuditDemoPlayer() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  const [time, setTime] = useState(0);
  const [duration, setDuration] = useState(DEMO_DURATION);
  const [playing, setPlaying] = useState(false);
  const [failed, setFailed] = useState(false);

  const active = chapterIndexAt(time);

  useEffect(() => {
    const v = videoRef.current;
    if (!v) return;
    const reduce =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!reduce) {
      v.muted = true;
      safePlay(v);
    }
  }, []);

  const seek = useCallback((t: number) => {
    const v = videoRef.current;
    if (!v) return;
    const d = v.duration || DEMO_DURATION;
    v.currentTime = Math.min(Math.max(0, t), d);
    setTime(v.currentTime);
  }, []);

  const toggle = useCallback(() => {
    const v = videoRef.current;
    if (!v) return;
    if (v.paused || v.ended) safePlay(v);
    else v.pause();
  }, []);

  const fullscreen = useCallback(() => {
    const el = stageRef.current;
    const v = videoRef.current as WebkitVideo | null;
    if (document.fullscreenElement) {
      void document.exitFullscreen();
    } else if (el && typeof el.requestFullscreen === "function") {
      void el.requestFullscreen();
    } else if (v && typeof v.webkitEnterFullscreen === "function") {
      v.webkitEnterFullscreen();
    }
  }, []);

  function onKeyDown(e: React.KeyboardEvent) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const v = videoRef.current;
    const now = v ? v.currentTime : time;
    switch (e.key) {
      case " ":
      case "k":
        toggle();
        break;
      case "ArrowLeft":
        seek(now - 5);
        break;
      case "ArrowRight":
        seek(now + 5);
        break;
      case "j":
        seek(now - 10);
        break;
      case "l":
        seek(now + 10);
        break;
      case "ArrowUp":
        seek(DEMO_CHAPTERS[Math.max(0, chapterIndexAt(now) - 1)].start);
        break;
      case "ArrowDown":
        seek(DEMO_CHAPTERS[Math.min(DEMO_CHAPTERS.length - 1, chapterIndexAt(now) + 1)].start);
        break;
      case "f":
        fullscreen();
        break;
      case "0":
        seek(0);
        break;
      default:
        return;
    }
    e.preventDefault();
  }

  const chapter = DEMO_CHAPTERS[active];

  return (
    <div>
      <div
        ref={stageRef}
        role="group"
        aria-label="Audit demo video. Space plays or pauses, arrow keys seek, F toggles full screen."
        tabIndex={0}
        onKeyDown={onKeyDown}
        data-testid="demo-stage"
        className="relative overflow-hidden rounded-card border border-control bg-black outline-none focus-visible:ring-2 focus-visible:ring-teal"
      >
        <video
          ref={videoRef}
          src={DEMO_VIDEO_SRC}
          poster={DEMO_POSTER_SRC}
          muted
          playsInline
          preload="metadata"
          onTimeUpdate={(e) => setTime(e.currentTarget.currentTime)}
          onLoadedMetadata={(e) => setDuration(e.currentTarget.duration || DEMO_DURATION)}
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          onEnded={() => setPlaying(false)}
          onError={() => setFailed(true)}
          onClick={toggle}
          className="aspect-video w-full bg-black"
        />
        <span className="pk-micro absolute left-3 top-3 rounded-full border border-control bg-black/70 px-3 py-1 text-fg">
          {DEMO_SYNTHETIC_LABEL}
        </span>
        {!playing && !failed ? (
          <button
            type="button"
            onClick={() => {
              toggle();
              stageRef.current?.focus();
            }}
            aria-label="Play the demo"
            className="absolute inset-0 m-auto flex h-20 w-20 items-center justify-center rounded-full bg-teal text-bg hover:brightness-110 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-fg"
          >
            <svg aria-hidden width="28" height="28" viewBox="0 0 24 24" fill="currentColor">
              <path d="M8 5v14l11-7z" />
            </svg>
          </button>
        ) : null}
        {failed ? (
          <p
            role="alert"
            data-testid="demo-error"
            className="pk-body absolute inset-0 m-0 flex items-center justify-center bg-black/80 p-6 text-center text-fg"
          >
            The video is not available right now. The transcript below has the full walkthrough.
          </p>
        ) : null}
      </div>

      <p
        className="pk-small m-0 mt-3 min-h-[3.5rem] max-w-[80ch] text-fg"
        aria-live="off"
        data-testid="demo-caption"
      >
        {chapter.caption}
      </p>

      <div className="mt-3 flex flex-wrap items-center gap-3 text-small text-muted">
        <button
          type="button"
          onClick={toggle}
          className="inline-flex min-h-11 items-center rounded-control border border-control px-4 text-fg hover:border-teal/60"
        >
          {playing ? "Pause" : "Play"}
        </button>
        <button
          type="button"
          onClick={fullscreen}
          className="inline-flex min-h-11 items-center rounded-control border border-control px-4 text-fg hover:border-teal/60"
        >
          Full screen
        </button>
        <span className="pk-mono ml-auto" aria-live="off">
          {formatTime(time)} / {formatTime(duration)}
        </span>
      </div>

      <ol aria-label="Chapters" className="mt-4 grid list-none gap-2 p-0 sm:grid-cols-2 lg:grid-cols-4">
        {DEMO_CHAPTERS.map((c, i) => {
          const on = i === active;
          return (
            <li key={c.start}>
              <button
                type="button"
                onClick={() => {
                  seek(c.start);
                  if (videoRef.current) safePlay(videoRef.current);
                }}
                aria-current={on ? "step" : undefined}
                data-active={on ? "true" : "false"}
                className={
                  "block min-h-11 w-full rounded-control border px-3 py-2 text-left text-small " +
                  (on
                    ? "border-teal bg-surface text-fg"
                    : "border-control bg-transparent text-muted hover:border-teal/60 hover:text-fg")
                }
              >
                <span className="pk-mono block text-muted">{formatTime(c.start)}</span>
                <span className="block">{c.title}</span>
                {c.inDevelopment ? (
                  <span
                    data-testid="in-development-badge"
                    className="pk-micro mt-1 inline-block rounded-full border border-control px-2 py-0.5 text-fg"
                  >
                    In development
                  </span>
                ) : null}
              </button>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
