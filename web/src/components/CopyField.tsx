import { useId, useState } from "react";

import { inputClasses } from "@/components/form/fieldStyles";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/cn";

/** A read-only value (like an invite link) with a Copy button. */
export function CopyField({ label, value }: { label: string; value: string }) {
  const id = useId();
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      setTimeout(() => {
        setCopied(false);
      }, 2000);
    } catch {
      // Clipboard blocked: select the text so it can be copied by hand.
      const input = document.getElementById(id);
      if (input instanceof HTMLInputElement) input.select();
    }
  };

  return (
    <div className="grid gap-1.5">
      <label htmlFor={id} className="text-sm font-medium">
        {label}
      </label>
      <div className="flex gap-2">
        <input
          id={id}
          readOnly
          value={value}
          onFocus={(e) => {
            e.currentTarget.select();
          }}
          className={cn(inputClasses(), "font-mono text-[12.5px]")}
        />
        <Button
          variant="quiet"
          onClick={() => {
            void copy();
          }}
          className="shrink-0"
        >
          {copied ? "Copied" : "Copy"}
        </Button>
      </div>
      <span role="status" className="sr-only">
        {copied ? "Copied to clipboard" : ""}
      </span>
    </div>
  );
}
