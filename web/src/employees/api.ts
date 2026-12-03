import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, call } from "@/api/client";
import type { components } from "@/api/schema";
import { compact } from "@/lib/compact";

export type Employee = components["schemas"]["EmployeeOut"];
export type EmployeePage = components["schemas"]["Page_EmployeeOut_"];
export type InviteBody = components["schemas"]["InviteEmployeeRequest"];
export type InviteResult = components["schemas"]["InviteEmployeeResponse"];
export type ImportResult = components["schemas"]["ImportEmployeesResponse"];
export type EmployeeStatus = Employee["status"];
export type EmployeeRole = Employee["role"];

export const PAGE_SIZE = 50;

export interface EmployeeFilters {
  q: string;
  status: EmployeeStatus | "";
  role: EmployeeRole | "";
  country: string;
  offset: number;
}

const keys = {
  all: ["employees"] as const,
  list: (filters: EmployeeFilters) => ["employees", "list", filters] as const,
  detail: (id: string) => ["employees", "detail", id] as const,
};

/** One page of employees. The previous page stays on screen while the next one loads. */
export function useEmployees(filters: EmployeeFilters) {
  return useQuery({
    queryKey: keys.list(filters),
    queryFn: () =>
      call(
        api.GET("/api/v1/employees", {
          params: {
            query: compact({
              q: filters.q || undefined,
              status: filters.status || undefined,
              role: filters.role || undefined,
              country: filters.country || undefined,
              limit: PAGE_SIZE,
              offset: filters.offset,
            }),
          },
        }),
      ),
    placeholderData: keepPreviousData,
  });
}

export function useEmployee(id: string) {
  return useQuery({
    queryKey: keys.detail(id),
    queryFn: () =>
      call(api.GET("/api/v1/employees/{employee_id}", { params: { path: { employee_id: id } } })),
    retry: false,
  });
}

export function useInviteEmployee() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: InviteBody) => call(api.POST("/api/v1/employees/invite", { body })),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: keys.all }),
  });
}

export function useImportEmployees() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return call(
        api.POST("/api/v1/employees/import", {
          // The generated type says string (OpenAPI "binary"); the browser sends the File.
          body: { file: "" },
          bodySerializer: () => form,
        }),
      );
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: keys.all }),
  });
}

export function useUpdateEmployee(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: { role?: EmployeeRole; status?: "active" | "disabled" }) =>
      call(
        api.PATCH("/api/v1/employees/{employee_id}", {
          params: { path: { employee_id: id } },
          body,
        }),
      ),
    onSuccess: (employee) => {
      queryClient.setQueryData(keys.detail(id), employee);
      return queryClient.invalidateQueries({ queryKey: ["employees", "list"] });
    },
  });
}

export function useReissueInvite(id: string) {
  return useMutation({
    mutationFn: () =>
      call(
        api.POST("/api/v1/employees/{employee_id}/invite", {
          params: { path: { employee_id: id } },
        }),
      ),
  });
}

export const STATUS_LABEL: Record<EmployeeStatus, string> = {
  active: "Active",
  invited: "Invited",
  disabled: "Disabled",
};
