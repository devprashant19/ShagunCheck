import { useEffect, useRef } from "react";
import { reducedMotion } from "../motion";

interface Particle {
  x: number;
  y: number;
  vx: number;
  vy: number;
  r: number;
  color: string;
}

export function HeroCanvas({ pulseActive }: { pulseActive: boolean }) {
  const ref = useRef<HTMLCanvasElement | null>(null);
  const pointer = useRef({ x: 0.5, y: 0.5 });

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const palette = ["#034f46", "#ffa946", "#ff6c4c", "#0b57d0"];
    const particles: Particle[] = Array.from({ length: 34 }, (_, i) => ({
      x: ((i * 73) % 100) / 100,
      y: ((i * 41) % 100) / 100,
      vx: ((i % 2 === 0 ? 1 : -1) * (0.0004 + (i % 5) * 0.00015)),
      vy: ((i % 3 === 0 ? 1 : -1) * (0.0003 + (i % 4) * 0.00015)),
      r: 2.2 + (i % 4) * 1.1,
      color: palette[i % palette.length]
    }));

    let raf = 0;
    let angle = 0;

    const resize = () => {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();
    window.addEventListener("resize", resize);

    const onMove = (e: MouseEvent) => {
      const rect = canvas.getBoundingClientRect();
      if (rect.width > 0 && rect.height > 0) {
        pointer.current = {
          x: Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width)),
          y: Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height))
        };
      }
    };
    window.addEventListener("mousemove", onMove, { passive: true });

    const draw = () => {
      const w = canvas.clientWidth || 400;
      const h = canvas.clientHeight || 360;
      ctx.clearRect(0, 0, w, h);

      const cx = w * 0.52 + (pointer.current.x - 0.5) * 18;
      const cy = h * 0.5 + (pointer.current.y - 0.5) * 18;

      // Update & draw gentle drifting telemetry particles + proximity threads
      if (!reducedMotion()) {
        for (const p of particles) {
          p.x = (p.x + p.vx + 1) % 1;
          p.y = (p.y + p.vy + 1) % 1;
        }
        angle += pulseActive ? 0.025 : 0.008;
      }

      for (let i = 0; i < particles.length; i++) {
        const a = particles[i];
        const ax = a.x * w;
        const ay = a.y * h;
        for (let j = i + 1; j < particles.length; j++) {
          const b = particles[j];
          const bx = b.x * w;
          const by = b.y * h;
          const d = Math.hypot(ax - bx, ay - by);
          if (d < 92) {
            ctx.strokeStyle = `rgba(3, 79, 70, ${(1 - d / 92) * 0.16})`;
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(ax, ay);
            ctx.lineTo(bx, by);
            ctx.stroke();
          }
        }
        ctx.fillStyle = a.color;
        ctx.globalAlpha = 0.65;
        ctx.beginPath();
        ctx.arc(ax, ay, a.r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;

      // 3D-projected rotating icosa/lotus shield rings
      for (let ring = 0; ring < 3; ring++) {
        const radius = 58 + ring * 30;
        const tilt = Math.cos(angle * (ring % 2 === 0 ? 1 : -0.8) + ring * 0.7);
        ctx.strokeStyle = ring === 0 ? "rgba(255, 169, 70, 0.55)" : ring === 1 ? "rgba(3, 79, 70, 0.35)" : "rgba(255, 108, 76, 0.3)";
        ctx.lineWidth = ring === 0 ? 2 : 1.4;
        ctx.beginPath();
        for (let k = 0; k <= 6; k++) {
          const th = (k / 6) * Math.PI * 2 + angle * (ring === 1 ? -1 : 1);
          const px = cx + Math.cos(th) * radius;
          const py = cy + Math.sin(th) * radius * (0.62 + 0.32 * tilt);
          if (k === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
        ctx.stroke();
      }

      // Central Raksha Shield emblem
      ctx.save();
      ctx.translate(cx, cy);
      ctx.fillStyle = "rgba(3, 79, 70, 0.92)";
      ctx.strokeStyle = "#ffa946";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(0, -40);
      ctx.lineTo(34, -25);
      ctx.quadraticCurveTo(34, 16, 0, 42);
      ctx.quadraticCurveTo(-34, 16, -34, -25);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      ctx.strokeStyle = "#ffffeb";
      ctx.lineWidth = 5;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.beginPath();
      ctx.moveTo(-13, 2);
      ctx.lineTo(-3, 12);
      ctx.lineTo(15, -10);
      ctx.stroke();
      ctx.restore();

      if (!reducedMotion()) {
        raf = requestAnimationFrame(draw);
      }
    };

    draw();
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", resize);
      window.removeEventListener("mousemove", onMove);
    };
  }, [pulseActive]);

  return <canvas ref={ref} className="hero-canvas" aria-hidden="true" />;
}
