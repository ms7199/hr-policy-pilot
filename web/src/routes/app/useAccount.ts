import { useOutletContext } from "react-router";

import type { Me } from "@/auth/hooks";

/** The logged-in account, loaded once by AppShell and shared with its pages. */
export function useAccount(): Me {
  return useOutletContext<Me>();
}
