import type { ButtonHTMLAttributes } from "react";

import { cn } from "@/lib/cn";

import { buttonClasses } from "./buttonStyles";
import type { ButtonSize, ButtonVariant } from "./buttonStyles";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
}

export function Button({
  variant = "primary",
  size = "md",
  className,
  type = "button",
  ...props
}: ButtonProps) {
  return <button type={type} className={cn(buttonClasses(variant, size), className)} {...props} />;
}

/** Arrow that nudges right on hover of the parent button or link. */
export function Arrow() {
  return (
    <span
      aria-hidden="true"
      className="transition-transform duration-200 ease-out group-hover:translate-x-[3px]"
    >
      →
    </span>
  );
}
