// Background footage for the hero: always playing, muted, looped, no controls.
export function HeroVideo() {
  return (
    <video
      className="absolute inset-0 h-full w-full object-cover object-[28%_50%]"
      poster="/video/temelin-poster.jpg"
      autoPlay
      muted
      loop
      playsInline
      preload="auto"
      aria-hidden="true"
    >
      <source src="/video/temelin.webm" type="video/webm" />
      <source src="/video/temelin.mp4" type="video/mp4" />
    </video>
  );
}
