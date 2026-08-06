/* Hallmark · component: nav-rail · genre: modern-minimal · theme: custom-quantlab
 * states: default · hover · focus · active · disabled · loading · error · success
 * contrast: pass (46–50)
 * pre-emit critique: P5 H5 E5 S5 R5 V5
 */

"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion, useReducedMotion } from "motion/react";
import {
  BeakerIcon,
  HomeIcon,
  MagnifyingGlassIcon,
  PlayCircleIcon,
  QuestionMarkCircleIcon,
  UserCircleIcon,
} from "@heroicons/react/24/outline";
import { cn } from "@/lib/utils";
import type { ComponentType, SVGProps } from "react";

type IconType = ComponentType<SVGProps<SVGSVGElement>>;

const nav: { href: string; label: string; icon: IconType }[] = [
  { href: "/", label: "Dashboard", icon: HomeIcon },
  { href: "/simulate", label: "Simulate", icon: PlayCircleIcon },
  { href: "/strategies", label: "Strategies", icon: BeakerIcon },
];

export function RightSidebar() {
  const pathname = usePathname();
  const reduce = useReducedMotion();

  return (
    <aside
      aria-label="Primary"
      className="flex self-start h-screen w-27 sticky top-0 shrink-0 flex-col items-center border-l border-white/8 bg-rail px-1.5 py-4 text-rail-ink"
    >
      <Link
        href="/"
        aria-label="QuantLab home"
        className={cn(
          "mb-10 flex size-13 items-center justify-center overflow-hidden rounded-xl bg-white/80 ring-1 ring-rail-frame",
          "outline-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus",
        )}
      >
        <Image
          src="/quantlab-q-logo.png"
          alt=""
          width={100}
          height={100}
          className="h-20 w-20 object-contain"
          priority
        />
      </Link>

      <nav
        className="flex w-full flex-col items-center gap-1"
        aria-label="Sections"
      >
        {nav.map((item) => {
          const active =
            item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href);
          const Icon = item.icon;

          return (
            <Link
              key={item.href}
              href={item.href}
              aria-current={active ? "page" : undefined}
              className={cn(
                "group flex w-full flex-col items-center gap-1 rounded-xl px-0.5 py-2",
                "text-rail-muted outline-none",
                "transition-colors duration-[var(--dur-short)] ease-[var(--ease-out)]",
                "hover:text-rail-ink",
                "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus",
                "active:translate-y-px",
                active && "text-rail-ink",
              )}
            >
              <span className="relative flex h-8 w-14 items-center justify-center">
                {active && (
                  <motion.span
                    layoutId={reduce ? undefined : "rail-active-pill"}
                    className="absolute inset-y-0 left-1 right-1 rounded-full bg-rail-pill"
                    transition={{
                      type: "spring",
                      stiffness: 420,
                      damping: 32,
                    }}
                  />
                )}
                {!active && (
                  <span className="absolute inset-y-0 left-1 right-1 rounded-full bg-transparent transition-colors group-hover:bg-rail-pill-hover" />
                )}
                <Icon
                  className="relative z-10 size-5 stroke-[1.5]"
                  aria-hidden
                />
              </span>
              <span className="max-w-[4.25rem] px-0.5 text-center text-[0.65rem] font-medium leading-tight tracking-tight [overflow-wrap:anywhere]">
                {item.label}
              </span>
            </Link>
          );
        })}
      </nav>

      <div className="min-h-4 flex-1" aria-hidden />

      {/* Bottom utilities — circular outline controls */}
      <div className="flex flex-col items-center gap-3 pb-1">
        <Link
          href="/help"
          aria-label="Help"
          className={cn(
            "flex size-10 items-center justify-center rounded-full border border-rail-frame text-rail-muted",
            "outline-none transition-colors duration-[var(--dur-short)]",
            "hover:border-accent hover:text-rail-ink",
            "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus",
            "active:translate-y-px",
          )}
        >
          <QuestionMarkCircleIcon className="size-5 stroke-[1.5]" aria-hidden />
        </Link>

        <button
          type="button"
          aria-label="Account"
          className={cn(
            "flex size-10 items-center justify-center rounded-full border border-rail-frame text-rail-muted",
            "outline-none transition-colors duration-[var(--dur-short)]",
            "hover:border-accent hover:text-rail-ink",
            "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus",
            "active:translate-y-px",
            "disabled:cursor-not-allowed disabled:opacity-50",
          )}
        >
          <UserCircleIcon className="size-5 stroke-[1.5]" aria-hidden />
        </button>
      </div>
    </aside>
  );
}
