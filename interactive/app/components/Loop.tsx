"use client";

import { useEffect, useRef, useState } from "react";

/** Silent loop that plays while on screen. It waits for the button when the reader asked for less motion. */
export function Loop({ src, poster, label }: { src: string; poster?: string; label: string }) {
  const ref = useRef<HTMLVideoElement>(null);
  const wanted = useRef(false);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    const video = ref.current!;
    wanted.current = !matchMedia("(prefers-reduced-motion: reduce)").matches;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting && wanted.current) video.play().catch(() => {});
        else video.pause();
      },
      { threshold: 0.3 },
    );
    observer.observe(video);
    return () => observer.disconnect();
  }, []);

  function toggle() {
    const video = ref.current!;
    wanted.current = video.paused;
    if (video.paused) video.play().catch(() => {});
    else video.pause();
  }

  return (
    <div>
      <video
        ref={ref}
        className="aspect-video w-full rounded-lg border border-border"
        src={src}
        poster={poster}
        aria-label={label}
        muted
        loop
        playsInline
        preload="none"
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
      />
      <button type="button" className="text-button mt-3" onClick={toggle}>
        {playing ? "Pause the loop" : "Play the loop"}
      </button>
    </div>
  );
}
