import { createBrowserRouter } from "react-router";
import type { RouteObject } from "react-router";

import { GuestOnly, RequireAuth } from "@/auth/guards";
import AppHome from "@/routes/app/AppHome";
import { AppShell } from "@/routes/app/AppShell";
import EmployeeDetailPage from "@/routes/app/employees/EmployeeDetailPage";
import EmployeesPage from "@/routes/app/employees/EmployeesPage";
import ImportEmployeesPage from "@/routes/app/employees/ImportEmployeesPage";
import InviteEmployeePage from "@/routes/app/employees/InviteEmployeePage";
import { HrOnly } from "@/routes/app/HrOnly";
import ProfilePage from "@/routes/app/ProfilePage";
import AcceptInvitePage from "@/routes/auth/AcceptInvitePage";
import LoginPage from "@/routes/auth/LoginPage";
import SignupPage from "@/routes/auth/SignupPage";
import HomePage from "@/routes/home/HomePage";
import NotFound from "@/routes/NotFound";

const devOnly: RouteObject[] = import.meta.env.DEV
  ? [
      {
        path: "/styleguide",
        lazy: async () => ({ Component: (await import("@/routes/Styleguide")).default }),
      },
    ]
  : [];

export const routes: RouteObject[] = [
  { path: "/", Component: HomePage },
  {
    Component: GuestOnly,
    children: [
      { path: "/login", Component: LoginPage },
      { path: "/signup", Component: SignupPage },
    ],
  },
  { path: "/accept-invite", Component: AcceptInvitePage },
  {
    path: "/app",
    Component: RequireAuth,
    children: [
      {
        Component: AppShell,
        children: [
          { index: true, Component: AppHome },
          { path: "profile", Component: ProfilePage },
          {
            path: "employees",
            Component: HrOnly,
            children: [
              { index: true, Component: EmployeesPage },
              { path: "invite", Component: InviteEmployeePage },
              { path: "import", Component: ImportEmployeesPage },
              { path: ":employeeId", Component: EmployeeDetailPage },
            ],
          },
        ],
      },
    ],
  },
  ...devOnly,
  { path: "*", Component: NotFound },
];

export function createRouter() {
  return createBrowserRouter(routes);
}
